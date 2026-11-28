
import streamlit as st
import subprocess
import tempfile
import os
from pathlib import Path
from faster_whisper import WhisperModel

# -------------------------------
# VIRELLO AI - VIDEO EDITOR
# -------------------------------

st.set_page_config(
    page_title="Virello AI",
    page_icon="🎬",
    layout="centered"
)

st.title("🎬 Virello AI")
st.subheader("Turn your videos into Reels and Shorts")

st.write(
    "Upload your video, add AI subtitles "
    "and convert it into a vertical video."
)

st.info("First version: MP4 videos up to 60 seconds and 50 MB.")

# Load the AI speech recognition model
@st.cache_resource
def load_model():
    return WhisperModel(
        "tiny",
        device="cpu",
        compute_type="int8"
    )

# Upload video
uploaded_file = st.file_uploader(
    "Choose an MP4 video",
    type=["mp4"]
)

add_subtitles = st.checkbox(
    "Generate automatic AI subtitles",
    value=True
)

if uploaded_file:

    video_bytes = uploaded_file.getvalue()

    if len(video_bytes) > 50 * 1024 * 1024:
        st.error("Video must be smaller than 50 MB.")

    else:
        st.video(video_bytes)

        if st.button("✨ Create my video", type="primary"):

            with tempfile.TemporaryDirectory() as temp_dir:

                input_path = os.path.join(
                    temp_dir, "input.mp4"
                )

                output_path = os.path.join(
                    temp_dir, "virello_output.mp4"
                )

                subtitle_path = os.path.join(
                    temp_dir, "captions.srt"
                )

                # Save uploaded video temporarily
                with open(input_path, "wb") as f:
                    f.write(video_bytes)

                try:
                    # Check video duration
                    probe = subprocess.run(
                        [
                            "ffprobe",
                            "-v", "error",
                            "-show_entries", "format=duration",
                            "-of",
                            "default=noprint_wrappers=1:nokey=1",
                            input_path
                        ],
                        capture_output=True,
                        text=True,
                        check=True,
                        timeout=30
                    )

                    duration = float(probe.stdout.strip())

                    if duration <= 0 or duration > 60:
                        st.error(
                            "Please upload a video between "
                            "1 and 60 seconds long."
                        )
                        st.stop()

                except Exception:
                    st.error(
                        "Could not read this video. "
                        "Please try another MP4 file."
                    )
                    st.stop()

                subtitle_filter = ""

                # Generate AI subtitles
                if add_subtitles:

                    try:
                        with st.spinner(
                            "AI is listening to your video..."
                        ):

                            model = load_model()

                            segments, info = model.transcribe(
                                input_path,
                                beam_size=1,
                                vad_filter=True
                            )

                            def timestamp(seconds):
                                hours = int(seconds // 3600)
                                minutes = int((seconds % 3600) // 60)
                                secs = int(seconds % 60)
                                millis = int(
                                    (seconds % 1) * 1000
                                )

                                return (
                                    f"{hours:02}:"
                                    f"{minutes:02}:"
                                    f"{secs:02},"
                                    f"{millis:03}"
                                )

                            with open(
                                subtitle_path,
                                "w",
                                encoding="utf-8"
                            ) as srt:

                                for index, segment in enumerate(
                                    segments, 1
                                ):
                                    text = (
                                        segment.text.strip()
                                        .replace("\n", " ")
                                    )

                                    srt.write(
                                        f"{index}\n"
                                        f"{timestamp(segment.start)} --> "
                                        f"{timestamp(segment.end)}\n"
                                        f"{text}\n\n"
                                    )

                        # Add subtitle filter
                        subtitle_filter = (
                            f",subtitles='{subtitle_path}'"
                            ":force_style='FontSize=18,"
                            "PrimaryColour=&H00FFFFFF,"
                            "OutlineColour=&H00000000,"
                            "Outline=2,Alignment=2,"
                            "MarginV=80'"
                        )

                    except Exception as error:
                        st.error(
                            "Subtitle generation failed. "
                            "Try again or turn off subtitles."
                        )
                        st.stop()

                # Convert video to vertical format
                st.info("Creating your vertical video...")

                video_filter = (
                    "scale=720:1280:"
                    "force_original_aspect_ratio=increase,"
                    "crop=720:1280"
                    + subtitle_filter
                )

                command = [
                    "ffmpeg",
                    "-y",
                    "-i", input_path,
                    "-vf", video_filter,
                    "-c:v", "libx264",
                    "-preset", "ultrafast",
                    "-crf", "28",
                    "-c:a", "aac",
                    "-b:a", "128k",
                    "-movflags", "+faststart",
                    output_path
                ]

                try:
                    with st.spinner(
                        "Editing your video..."
                    ):
                        result = subprocess.run(
                            command,
                            capture_output=True,
                            text=True,
                            timeout=300
                        )

                    if result.returncode != 0:
                        st.error(
                            "Video processing failed. "
                            "The server may not support this video."
                        )
                        st.stop()

                    if not os.path.exists(output_path):
                        st.error("Output video was not created.")
                        st.stop()

                    st.success("Your video is ready!")

                    st.video(output_path)

                    with open(output_path, "rb") as video:
                        st.download_button(
                            label="⬇️ Download my video",
                            data=video.read(),
                            file_name="virello_reel.mp4",
                            mime="video/mp4"
                        )

                except subprocess.TimeoutExpired:
                    st.error(
                        "Processing took too long. "
                        "Try a shorter video."
                    )

                except Exception:
                    st.error(
                        "Something went wrong during editing."
                    )

st.divider()

st.caption("Virello AI | Create. Edit. Share.")
                      
