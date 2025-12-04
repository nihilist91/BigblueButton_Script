#!/usr/bin/env bash
set -euo pipefail

# download_bbb.sh
# Download BigBlueButton presentation webcam + deskshare recordings and merge with ffmpeg.
# Usage: download_bbb.sh [OPTIONS] <playback_url_or_meetingId>

prog_name=$(basename "$0")

usage() {
  cat <<EOF
Usage: $prog_name [options] <playback_url_or_meetingId>

Options:
  -u URL    Base BigBlueButton URL (e.g. https://visioconference.example.ac.com). Can also be set via BBB_BASE_URL env var.
  -o DIR    Output directory (default: meetingId)
  -n NAME   Use NAME as output filename (default: presentation.webm inside output dir)
  -h        Show this help and exit

Examples:
  $prog_name "https://visioconference.example.ac.com/playback/presentation/2.3/MEETINGID"
  $prog_name -u https://visioconference.example.ac.com MEETINGID -o my-presentation

This script requires either curl or wget and ffmpeg in PATH.
EOF
}

if [[ ${#@} -eq 0 ]]; then
  usage
  exit 1
fi

BASE_URL="${BBB_BASE_URL:-}"
OUTDIR=""
OUTNAME="presentation.webm"

while getopts ":u:o:n:h" opt; do
  case "$opt" in
    u) BASE_URL="$OPTARG" ;;
    o) OUTDIR="$OPTARG" ;;
    n) OUTNAME="$OPTARG" ;;
    h) usage; exit 0 ;;
    :) echo "Option -$OPTARG requires an argument." >&2; usage; exit 2 ;;
    *) usage; exit 2 ;;
  esac
done
shift $((OPTIND-1))

INPUT="$1"

# Try to extract meetingId from a playback URL like ...?meetingId=... or last path segment
extract_meeting_id() {
  local s="$1"
  # if contains meetingId= in query
  if echo "$s" | grep -q "meetingId="; then
    echo "$s" | sed -n 's/.*meetingId=\([^&?#]*\).*/\1/p'
    return
  fi
  # if contains /presentation/<id>/ or similar
  if echo "$s" | grep -q "/presentation/"; then
    echo "$s" | sed -n 's#.*/presentation/\([^/?#]*\).*#\1#p'
    return
  fi
  # otherwise assume it's already an id
  echo "$s"
}

MEETING_ID=$(extract_meeting_id "$INPUT")

if [[ -z "$MEETING_ID" ]]; then
  echo "Unable to determine meetingId from input: $INPUT" >&2
  exit 3
fi

if [[ -z "$BASE_URL" ]]; then
  echo "Base URL not set. Provide with -u or set BBB_BASE_URL env var." >&2
  usage
  exit 4
fi

if [[ -z "$OUTDIR" ]]; then
  OUTDIR="$MEETING_ID"
fi

mkdir -p "$OUTDIR"
pushd "$OUTDIR" >/dev/null

download_file() {
  local url="$1"
  local out="$2"
  if command -v curl >/dev/null 2>&1; then
    if curl -fSL -o "$out" "$url"; then
      return 0
    else
      rm -f "$out" || true
      return 1
    fi
  elif command -v wget >/dev/null 2>&1; then
    if wget -q -O "$out" "$url"; then
      return 0
    else
      rm -f "$out" || true
      return 1
    fi
  else
    echo "Neither curl nor wget found in PATH. Install one and retry." >&2
    exit 5
  fi
}

WEBCAM_FILE="webcams.webm"
DESK_FILE="deskshare.webm"
BASE="$BASE_URL"

WEBCAM_URL="$BASE/presentation/$MEETING_ID/video/$WEBCAM_FILE"
DESK_URL="$BASE/presentation/$MEETING_ID/deskshare/$DESK_FILE"

echo "Downloading from:"
echo " - webcams: $WEBCAM_URL"
echo " - deskshare: $DESK_URL"

WEB_OK=1
DESK_OK=1

if download_file "$WEBCAM_URL" "$WEBCAM_FILE"; then
  echo "Downloaded $WEBCAM_FILE"
  WEB_OK=0
else
  echo "No webcams recording found at $WEBCAM_URL (or download failed)." >&2
fi

if download_file "$DESK_URL" "$DESK_FILE"; then
  echo "Downloaded $DESK_FILE"
  DESK_OK=0
else
  echo "No deskshare recording found at $DESK_URL (or download failed)." >&2
fi

if [[ $WEB_OK -ne 0 && $DESK_OK -ne 0 ]]; then
  echo "Neither webcams nor deskshare recordings were downloaded. Exiting." >&2
  popd >/dev/null
  exit 6
fi

# If ffmpeg is not available and both files exist, advise user
if [[ $WEB_OK -eq 0 && $DESK_OK -eq 0 ]]; then
  if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "ffmpeg not found in PATH. Install ffmpeg to merge files, or move one file to $OUTNAME manually." >&2
    echo "Both files downloaded into $(pwd):"; ls -l "$WEBCAM_FILE" "$DESK_FILE"
    popd >/dev/null
    exit 7
  fi
  echo "Merging $WEBCAM_FILE and $DESK_FILE into $OUTNAME (container copy)."
  # Use -y to overwrite output if exists
  ffmpeg -y -i "$WEBCAM_FILE" -i "$DESK_FILE" -c copy "$OUTNAME"
  echo "Merged output: $(pwd)/$OUTNAME"
  popd >/dev/null
  exit 0
fi

# If only one exists, just rename/copy it to OUTNAME
if [[ $WEB_OK -eq 0 ]]; then
  echo "Only webcams available — using it as $OUTNAME"
  mv -f "$WEBCAM_FILE" "$OUTNAME"
  echo "Output: $(pwd)/$OUTNAME"
  popd >/dev/null
  exit 0
fi

if [[ $DESK_OK -eq 0 ]]; then
  echo "Only deskshare available — using it as $OUTNAME"
  mv -f "$DESK_FILE" "$OUTNAME"
  echo "Output: $(pwd)/$OUTNAME"
  popd >/dev/null
  exit 0
fi

popd >/dev/null
