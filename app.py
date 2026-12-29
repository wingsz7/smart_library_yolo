import json
from pathlib import Path
import time
from typing import Dict, List, Optional

import cv2
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.camera import fit_dimensions, open_video_source, resize_to_fit
from src.database import DatabaseManager
from src.detector import PersonDetector
from src.history import build_occupancy_sessions, get_current_seat_durations
from src.seat_manager import SeatConfig, SeatManager, load_seats_config


st.set_page_config(
    page_title="Smart Library — Monitoring kursi",
    page_icon=":material/local_library:",
    layout="wide",
)


@st.cache_resource
def get_detector(model_path: str, conf_threshold: float, imgsz: int) -> PersonDetector:
    return PersonDetector(
        model_path=model_path,
        conf_threshold=conf_threshold,
        device="cpu",
        imgsz=imgsz,
    )


def list_sample_videos() -> List[str]:
    video_dir = Path("sample_videos")
    if not video_dir.exists():
        return []
    exts = {".mp4", ".avi", ".mov", ".mkv"}
    return sorted(str(p) for p in video_dir.iterdir() if p.is_file() and p.suffix.lower() in exts)


def list_models() -> List[str]:
    model_dir = Path("models")
    if not model_dir.exists():
        return ["models/yolo11n.pt"]
    pts = sorted(str(p).replace("\\", "/") for p in model_dir.glob("*.pt"))
    return pts if pts else ["models/yolo11n.pt"]


def load_raw_seat_metadata(config_path: str = "config/seats.json") -> Optional[dict]:
    path = Path(config_path)
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_floorplan_image(
    seats: List[SeatConfig],
    status_map: Dict[str, str],
    frame_w: int,
    frame_h: int,
) -> np.ndarray:
    """Menggambar denah posisi kursi yang ringan untuk pembaruan real-time."""
    canvas_w = 560
    canvas_h = 380
    # Latar warm surface (#F3EDE0) agar menyatu dengan tema Stitch
    img = np.full((canvas_h, canvas_w, 3), (243, 237, 224), dtype=np.uint8)

    pad = 24
    usable_w = canvas_w - 2 * pad
    usable_h = canvas_h - 2 * pad
    scale = min(usable_w / max(frame_w, 1), usable_h / max(frame_h, 1))

    offset_x = (canvas_w - int(frame_w * scale)) // 2
    offset_y = (canvas_h - int(frame_h * scale)) // 2

    for seat in seats:
        x1 = offset_x + int(seat.x1 * scale)
        y1 = offset_y + int(seat.y1 * scale)
        x2 = offset_x + int(seat.x2 * scale)
        y2 = offset_y + int(seat.y2 * scale)

        is_occupied = status_map.get(seat.seat_id, "empty") == "occupied"
        fill_rgb = (254, 226, 226) if is_occupied else (220, 252, 231)
        border_rgb = (220, 38, 38) if is_occupied else (22, 163, 74)
        label_status = "TERISI" if is_occupied else "KOSONG"

        cv2.rectangle(img, (x1, y1), (x2, y2), fill_rgb, -1)
        cv2.rectangle(img, (x1, y1), (x2, y2), border_rgb, 2)

        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2
        cv2.putText(
            img,
            seat.seat_id,
            (max(cx - 12, x1 + 4), max(cy - 4, y1 + 16)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (28, 25, 23),
            2,
        )
        cv2.putText(
            img,
            label_status,
            (max(cx - 26, x1 + 4), min(cy + 14, y2 - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            border_rgb,
            1,
        )

    return img


def render_metrics(placeholder, total: int, empty: int, occupied: int) -> None:
    occupancy_pct = (occupied / total * 100.0) if total > 0 else 0.0
    with placeholder.container():
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total kursi", total, border=True)
        c2.metric("Kursi kosong", empty, border=True)
        c3.metric("Kursi terisi", occupied, border=True)
        c4.metric("Okupansi", f"{occupancy_pct:.1f}%", border=True)


def render_history_and_charts(
    history_placeholder,
    charts_placeholder,
    db: DatabaseManager,
    seat_codes: List[str],
    status_map: Dict[str, str],
    tick: int = 0,
) -> None:
    events = db.fetch_events()
    sessions = build_occupancy_sessions(events)
    current_durations = get_current_seat_durations(events, seat_codes)

    with history_placeholder.container():
        if sessions:
            df_sessions = pd.DataFrame(sessions)[
                ["seat_code", "start_time", "end_time", "duration_text"]
            ].rename(
                columns={
                    "seat_code": "ID kursi",
                    "start_time": "Mulai terisi",
                    "end_time": "Terdeteksi kosong",
                    "duration_text": "Durasi terisi",
                }
            )
            st.dataframe(df_sessions, width="stretch", hide_index=True)
        else:
            st.caption("Belum ada riwayat penggunaan kursi yang tercatat.")

        if seat_codes:
            st.caption("Status berjalan per kursi")
            dur_rows = [
                {
                    "ID kursi": code,
                    "Status": "Terisi" if status_map.get(code, "empty") == "occupied" else "Kosong",
                    "Sejak": current_durations[code]["since"] or "-",
                    "Durasi berjalan": current_durations[code]["duration_text"],
                }
                for code in seat_codes
            ]
            st.dataframe(pd.DataFrame(dur_rows), width="stretch", hide_index=True)

    with charts_placeholder.container():
        col_left, col_right = st.columns(2)

        with col_left:
            occupied_count = sum(1 for v in status_map.values() if v == "occupied")
            empty_count = max(len(seat_codes) - occupied_count, 0)
            fig_pie = px.pie(
                names=["Kosong", "Terisi"],
                values=[empty_count, occupied_count],
                color=["Kosong", "Terisi"],
                color_discrete_map={"Kosong": "#16a34a", "Terisi": "#dc2626"},
                title="Proporsi kursi saat ini",
                hole=0.48,
            )
            fig_pie.update_layout(height=300, margin={"l": 10, "r": 10, "t": 40, "b": 10})
            st.plotly_chart(fig_pie, width="stretch", key=f"chart_pie_{tick}")

        with col_right:
            if sessions:
                df_stats = (
                    pd.DataFrame(sessions)
                    .groupby("seat_code", as_index=False)["duration_seconds"]
                    .sum()
                )
                df_stats["duration_minutes"] = (df_stats["duration_seconds"] / 60.0).round(2)
                fig_bar = px.bar(
                    df_stats,
                    x="seat_code",
                    y="duration_minutes",
                    title="Total durasi terisi per kursi (menit)",
                    labels={"seat_code": "ID kursi", "duration_minutes": "Durasi (menit)"},
                    color_discrete_sequence=["#1d4ed8"],
                )
                fig_bar.update_layout(height=300, margin={"l": 10, "r": 10, "t": 40, "b": 10})
                st.plotly_chart(fig_bar, width="stretch", key=f"chart_bar_{tick}")
            else:
                st.caption("Grafik durasi per kursi muncul setelah ada sesi terisi yang tercatat.")


def main() -> None:
    if "monitoring" not in st.session_state:
        st.session_state.monitoring = False

    header_left, header_right = st.columns([4, 1], vertical_alignment="center")
    with header_left:
        st.title("Smart Library", anchor=False)
        st.caption("Pemantauan ketersediaan kursi perpustakaan berbasis YOLO")
    with header_right:
        if st.session_state.monitoring:
            st.badge("Monitoring aktif", icon=":material/fiber_manual_record:", color="green")
        else:
            st.badge("Standby", icon=":material/pause_circle:", color="gray")

    config_path = "config/seats.json"
    db_path = "data/smart_library.db"
    raw_meta = load_raw_seat_metadata(config_path)

    if raw_meta is None or not raw_meta.get("seats"):
        st.warning(
            "Konfigurasi ROI kursi (`config/seats.json`) belum tersedia. "
            "Jalankan `python roi_setup.py` terlebih dahulu di terminal.",
            title="ROI belum diatur",
            icon=":material/warning:",
        )
        return

    db = DatabaseManager(db_path)
    base_seats = load_seats_config(config_path)
    db.sync_seats(base_seats)
    seat_codes = [s.seat_id for s in base_seats]

    # Sidebar ringkas & terstruktur (mengikuti desain Stitch)
    st.sidebar.subheader("Kontrol kamera", anchor=False)
    st.sidebar.caption("Panel operator")
    source_type = st.sidebar.segmented_control(
        "Sumber video",
        options=["Webcam", "File video"],
        default="Webcam",
    )

    if source_type == "Webcam":
        cam_index = st.sidebar.number_input("Index kamera", min_value=0, max_value=5, value=0, step=1)
        video_source = str(int(cam_index))
    else:
        samples = list_sample_videos()
        if samples:
            video_source = st.sidebar.selectbox("Pilih file video", samples)
        else:
            video_source = st.sidebar.text_input("Path file video", value="sample_videos/test.mp4")

    col_btn1, col_btn2 = st.sidebar.columns(2)
    if col_btn1.button("Mulai", icon=":material/play_arrow:", width="stretch", type="primary"):
        st.session_state.monitoring = True
        st.rerun()
    if col_btn2.button("Stop", icon=":material/stop:", width="stretch"):
        st.session_state.monitoring = False
        st.rerun()

    with st.sidebar.expander("Pengaturan", icon=":material/tune:"):
        model_options = list_models()
        model_path = st.selectbox("Model YOLO (CPU)", model_options, index=0)
        conf_threshold = st.slider("Confidence", 0.1, 0.9, 0.3, 0.05)
        imgsz = st.select_slider("Resolusi deteksi", options=[320, 416, 480, 640], value=480)
        frame_skip = st.slider("Frame skip", 1, 5, 2, 1)
        match_method = st.selectbox("Metode ROI", ["overlap", "center", "bottom_center"])
        overlap_threshold = st.slider("Overlap minimum", 0.05, 0.6, 0.25, 0.05)
        occupied_debounce = st.number_input("Debounce terisi (detik)", 0.0, 10.0, 2.5, 0.5)
        empty_debounce = st.number_input("Debounce kosong (detik)", 0.0, 30.0, 3.0, 0.5)

    st.sidebar.caption("Konfigurasi denah: `config/seats.json`")

    # Ringkasan metrik
    metrics_placeholder = st.empty()

    # Tampilan utama: Video + Denah dalam card bersih
    col_video, col_map = st.columns([1.35, 1.0])
    with col_video:
        with st.container(border=True):
            st.subheader("Tampilan kamera", anchor=False)
            video_placeholder = st.empty()
            st.caption("Kotak biru: deteksi `person` · Hijau: ROI kosong · Merah: ROI terisi")
    with col_map:
        with st.container(border=True):
            st.subheader("Denah posisi kursi", anchor=False)
            floorplan_placeholder = st.empty()
            st.caption(":green-badge[Kosong] :red-badge[Terisi]")

    # Bagian bawah memakai tabs agar rapi
    tab_history, tab_stats = st.tabs(
        [":material/history: Riwayat penggunaan", ":material/bar_chart: Statistik okupansi"]
    )
    with tab_history:
        history_placeholder = st.empty()
    with tab_stats:
        charts_placeholder = st.empty()

    # Data awal dari DB saat standby
    initial_events = db.fetch_events()
    initial_durations = get_current_seat_durations(initial_events, seat_codes)
    status_map = {code: initial_durations[code]["status"] for code in seat_codes}
    empty_cnt = sum(1 for v in status_map.values() if v == "empty")
    occupied_cnt = len(seat_codes) - empty_cnt

    render_metrics(metrics_placeholder, len(seat_codes), empty_cnt, occupied_cnt)
    floorplan_placeholder.image(
        build_floorplan_image(
            base_seats,
            status_map,
            int(raw_meta.get("frame_width", 640)),
            int(raw_meta.get("frame_height", 480)),
        ),
        channels="RGB",
        width="stretch",
    )
    render_history_and_charts(
        history_placeholder, charts_placeholder, db, seat_codes, status_map, tick=0
    )

    if not st.session_state.monitoring:
        video_placeholder.info(
            "Tekan **Mulai** di panel kiri untuk memulai pemantauan real-time.",
            icon=":material/videocam:",
        )
        return

    # Loop monitoring real-time
    try:
        cap = open_video_source(video_source)
    except FileNotFoundError as err:
        st.error(str(err))
        st.session_state.monitoring = False
        return

    if not cap.isOpened():
        st.error(f"Sumber video tidak dapat dibuka: {video_source}")
        st.session_state.monitoring = False
        return

    raw_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    raw_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_w, frame_h = fit_dimensions(raw_w, raw_h)
    scaled_seats = load_seats_config(config_path, target_size=(frame_w, frame_h))

    detector = get_detector(model_path, conf_threshold, imgsz)
    seat_manager = SeatManager(
        seats=scaled_seats,
        method=match_method,
        overlap_threshold=overlap_threshold,
        occupied_debounce_sec=float(occupied_debounce),
        empty_debounce_sec=float(empty_debounce),
    )

    is_webcam = video_source.isdigit()
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    if not is_webcam and (video_fps <= 0 or video_fps > 120):
        video_fps = 30.0
    target_frame_time = (1.0 / video_fps) if not is_webcam else 0.0

    prev_time = time.perf_counter()
    fps_avg = 0.0
    frame_idx = 0
    ui_tick = 1
    last_detections = []

    try:
        while st.session_state.monitoring:
            frame_start = time.perf_counter()
            ret, frame = cap.read()
            if not ret:
                st.info("Pemutaran video selesai.", icon=":material/check_circle:")
                st.session_state.monitoring = False
                break

            frame = resize_to_fit(frame)
            if frame_idx % frame_skip == 0:
                last_detections = detector.detect(frame)
            frame_idx += 1

            detections = last_detections
            updates = seat_manager.update(detections)

            any_changed = False
            for state, changed_to in updates:
                if changed_to is not None:
                    db.record_event(state.config.seat_id, changed_to)
                    any_changed = True

            for det in detections:
                cv2.rectangle(frame, (det.x1, det.y1), (det.x2, det.y2), (255, 180, 0), 1)
                cv2.putText(
                    frame,
                    f"person {det.confidence:.2f}",
                    (det.x1, max(det.y1 - 6, 18)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (255, 180, 0),
                    1,
                )

            for state in seat_manager.states.values():
                seat = state.config
                color = (0, 0, 255) if state.status == "occupied" else (0, 200, 0)
                status_text = "TERISI" if state.status == "occupied" else "KOSONG"
                cv2.rectangle(frame, (seat.x1, seat.y1), (seat.x2, seat.y2), color, 2)
                cv2.putText(
                    frame,
                    f"{seat.seat_id}: {status_text}",
                    (seat.x1, max(seat.y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2,
                )

            now_perf = time.perf_counter()
            dt = now_perf - prev_time
            prev_time = now_perf
            fps_curr = 1.0 / dt if dt > 0 else 0.0
            fps_avg = fps_curr if fps_avg == 0.0 else (0.9 * fps_avg + 0.1 * fps_curr)

            cv2.putText(
                frame,
                f"FPS: {fps_avg:.1f}",
                (10, 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )

            ok_enc, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
            if ok_enc:
                video_placeholder.image(buf.tobytes(), width="stretch")

            if any_changed:
                summary = seat_manager.summary()
                live_status_map = {
                    sid: st_obj.status for sid, st_obj in seat_manager.states.items()
                }
                render_metrics(
                    metrics_placeholder,
                    summary["total"],
                    summary["empty"],
                    summary["occupied"],
                )
                floorplan_placeholder.image(
                    build_floorplan_image(scaled_seats, live_status_map, frame_w, frame_h),
                    channels="RGB",
                    width="stretch",
                )
                render_history_and_charts(
                    history_placeholder,
                    charts_placeholder,
                    db,
                    seat_codes,
                    live_status_map,
                    tick=ui_tick,
                )
                ui_tick += 1

            if not is_webcam:
                elapsed = time.perf_counter() - frame_start
                if elapsed < target_frame_time:
                    time.sleep(target_frame_time - elapsed)
            else:
                time.sleep(0.02)
    except Exception as exc:
        st.error(f"Terjadi kesalahan saat monitoring: {exc}")
    finally:
        cap.release()


if __name__ == "__main__":
    main()
