#!/usr/bin/env python3
"""
download_bbb.py
Download BigBlueButton presentation webcam + deskshare recordings and merge with ffmpeg.
Cross-platform Python version with better Windows support.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Optional, Tuple

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    import urllib.request


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

    @classmethod
    def disable(cls):
        """Disable colors (for Windows cmd or when piping)."""
        cls.GREEN = cls.YELLOW = cls.RED = cls.BLUE = cls.RESET = cls.BOLD = ''


# Disable colors on Windows if not using modern terminal
if sys.platform == 'win32' and not os.environ.get('WT_SESSION'):
    Colors.disable()


def print_info(msg: str):
    """Print info message."""
    print(f"{Colors.BLUE}ℹ{Colors.RESET} {msg}")


def print_success(msg: str):
    """Print success message."""
    print(f"{Colors.GREEN}✓{Colors.RESET} {msg}")


def print_warning(msg: str):
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠{Colors.RESET} {msg}", file=sys.stderr)


def print_error(msg: str):
    """Print error message."""
    print(f"{Colors.RED}✗{Colors.RESET} {msg}", file=sys.stderr)


def extract_meeting_id(input_str: str) -> Optional[str]:
    """
    Extract meetingId from a BBB playback URL or return the input if it's already an ID.
    
    Args:
        input_str: Playback URL or meetingId
        
    Returns:
        Extracted meetingId or None if unable to extract
    """
    # Try to extract from query parameter: ?meetingId=...
    match = re.search(r'meetingId=([^&?#]+)', input_str)
    if match:
        return match.group(1)
    
    # Try to extract from path: /presentation/<id>/
    match = re.search(r'/presentation/([^/?#]+)', input_str)
    if match:
        return match.group(1)
    
    # Assume it's already a meetingId
    return input_str if input_str else None


def download_file(url: str, output_path: Path) -> bool:
    """
    Download a file from URL to output_path.
    
    Args:
        url: URL to download from
        output_path: Path to save the file
        
    Returns:
        True if successful, False otherwise
    """
    try:
        if REQUESTS_AVAILABLE:
            response = requests.get(url, stream=True, timeout=30)
            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                return True
            else:
                return False
        else:
            # Fallback to urllib
            urllib.request.urlretrieve(url, output_path)
            return True
    except Exception as e:
        print_warning(f"Download failed: {e}")
        if output_path.exists():
            output_path.unlink()
        return False


def check_ffmpeg() -> bool:
    """Check if ffmpeg is available in PATH."""
    return shutil.which('ffmpeg') is not None


def merge_videos(webcam_file: Path, deskshare_file: Path, output_file: Path) -> bool:
    """
    Merge webcam and deskshare videos using ffmpeg.
    
    Args:
        webcam_file: Path to webcam video
        deskshare_file: Path to deskshare video
        output_file: Path to output merged video
        
    Returns:
        True if successful, False otherwise
    """
    try:
        cmd = [
            'ffmpeg',
            '-y',  # Overwrite output file
            '-i', str(webcam_file),
            '-i', str(deskshare_file),
            '-c', 'copy',  # Copy streams without re-encoding
            str(output_file)
        ]
        
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        return result.returncode == 0
    except Exception as e:
        print_error(f"ffmpeg failed: {e}")
        return False


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Download and merge BigBlueButton presentation recordings.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "https://bbb-server.org/playback/presentation/2.3/MEETINGID"
  %(prog)s -u https://bbb-server.org MEETINGID -o my-presentation
  %(prog)s -u https://bbb-server.org MEETINGID --no-merge

Environment Variables:
  BBB_BASE_URL    Default base URL for BBB server
        """
    )
    
    parser.add_argument(
        'input',
        help='Playback URL or meetingId'
    )
    parser.add_argument(
        '-u', '--url',
        dest='base_url',
        help='Base BigBlueButton URL (e.g., https://bbb-server.org)',
        default=os.environ.get('BBB_BASE_URL', '')
    )
    parser.add_argument(
        '-o', '--output',
        dest='output_dir',
        help='Output directory (default: meetingId)',
        default=None
    )
    parser.add_argument(
        '-n', '--name',
        dest='output_name',
        help='Output filename (default: presentation.webm)',
        default='presentation.webm'
    )
    parser.add_argument(
        '--no-merge',
        action='store_true',
        help='Download files without merging'
    )
    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Disable colored output'
    )
    
    args = parser.parse_args()
    
    if args.no_color:
        Colors.disable()
    
    # Extract meeting ID
    meeting_id = extract_meeting_id(args.input)
    if not meeting_id:
        print_error(f"Unable to determine meetingId from input: {args.input}")
        return 3
    
    print_info(f"Meeting ID: {Colors.BOLD}{meeting_id}{Colors.RESET}")
    
    # Check base URL
    if not args.base_url:
        print_error("Base URL not set. Provide with -u or set BBB_BASE_URL env var.")
        parser.print_help()
        return 4
    
    # Set output directory
    output_dir = Path(args.output_dir) if args.output_dir else Path(meeting_id)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Define file paths
    webcam_file = output_dir / 'webcams.webm'
    deskshare_file = output_dir / 'deskshare.webm'
    output_file = output_dir / args.output_name
    
    # Build URLs
    base_url = args.base_url.rstrip('/')
    webcam_url = f"{base_url}/presentation/{meeting_id}/video/webcams.webm"
    deskshare_url = f"{base_url}/presentation/{meeting_id}/deskshare/deskshare.webm"
    
    print_info("Downloading from:")
    print(f"  - webcams: {webcam_url}")
    print(f"  - deskshare: {deskshare_url}")
    
    # Download files
    webcam_ok = download_file(webcam_url, webcam_file)
    if webcam_ok:
        print_success(f"Downloaded {webcam_file.name} ({webcam_file.stat().st_size:,} bytes)")
    else:
        print_warning(f"No webcams recording found or download failed")
    
    deskshare_ok = download_file(deskshare_url, deskshare_file)
    if deskshare_ok:
        print_success(f"Downloaded {deskshare_file.name} ({deskshare_file.stat().st_size:,} bytes)")
    else:
        print_warning(f"No deskshare recording found or download failed")
    
    # Check if at least one file was downloaded
    if not webcam_ok and not deskshare_ok:
        print_error("Neither webcams nor deskshare recordings were downloaded.")
        return 6
    
    # Handle merging or single file
    if webcam_ok and deskshare_ok:
        if args.no_merge:
            print_info(f"Files downloaded to {output_dir.absolute()}")
            print_info("Skipping merge (--no-merge specified)")
            return 0
        
        if not check_ffmpeg():
            print_error("ffmpeg not found in PATH.")
            print_info(f"Both files downloaded to {output_dir.absolute()}")
            print_info("Install ffmpeg to merge, or use --no-merge to skip merging")
            return 7
        
        print_info(f"Merging {webcam_file.name} and {deskshare_file.name}...")
        if merge_videos(webcam_file, deskshare_file, output_file):
            print_success(f"Merged output: {output_file.absolute()}")
            # Optionally delete source files
            # webcam_file.unlink()
            # deskshare_file.unlink()
            return 0
        else:
            print_error("Merge failed")
            return 8
    
    # Only one file exists - use it as output
    if webcam_ok:
        print_info(f"Only webcams available — using as {args.output_name}")
        webcam_file.rename(output_file)
        print_success(f"Output: {output_file.absolute()}")
        return 0
    
    if deskshare_ok:
        print_info(f"Only deskshare available — using as {args.output_name}")
        deskshare_file.rename(output_file)
        print_success(f"Output: {output_file.absolute()}")
        return 0
    
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print_warning("\nInterrupted by user")
        sys.exit(130)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)
