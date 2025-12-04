# BigBlueButton Recording Downloader

Download and merge BigBlueButton presentation recordings (webcams + deskshare) with ffmpeg.

Available in both **Bash** and **Python** versions for maximum compatibility.

## Features

- 📥 Downloads webcam and deskshare recordings from BBB playback URLs
- 🔗 Automatically extracts meetingId from playback URLs
- 🎬 Merges recordings using ffmpeg (fast container copy, no re-encoding)
- 🐧 Bash version: Works with curl or wget
- 🐍 Python version: Cross-platform with better Windows support, colored output, progress info
- ⚙️ Configurable base URL and output directory

## Requirements

### Bash Version

- Bash (works on Linux, macOS, WSL, Git Bash on Windows)
- `ffmpeg` in PATH
- `curl` or `wget` in PATH

### Python Version

- Python 3.6+
- `ffmpeg` in PATH
- `requests` library (optional, falls back to urllib if not available)

## Installation

1. Clone this repository:

```bash
git clone https://github.com/YOUR_USERNAME/BigblueButton_Script.git
cd BigblueButton_Script
```

2a. **For Bash version** - Make executable:

```bash
chmod +x download_bbb.sh
```

2b. **For Python version** - Install dependencies (optional):

```bash
pip install -r requirements.txt
```

Or make executable:

```bash
chmod +x download_bbb.py
```

## Usage

### Bash Version

#### Basic Usage

```bash
./download_bbb.sh "https://your-bbb-server.org/playback/presentation/2.3/MEETINGID"
```

#### With Options

```bash
./download_bbb.sh -u https://your-bbb-server.org -o my-presentation MEETINGID
```

#### Using Environment Variable

```bash
export BBB_BASE_URL=https://your-bbb-server.org
./download_bbb.sh MEETINGID
```

### Python Version

#### Basic Usage

```bash
python download_bbb.py -u https://your-bbb-server.org MEETINGID
```

Or on Windows:

```cmd
python download_bbb.py -u https://your-bbb-server.org MEETINGID
```

#### With Options

```bash
python download_bbb.py -u https://your-bbb-server.org -o my-presentation MEETINGID
```

#### Download Without Merging

```bash
python download_bbb.py -u https://your-bbb-server.org --no-merge MEETINGID
```

#### Using Environment Variable

```bash
export BBB_BASE_URL=https://your-bbb-server.org
python download_bbb.py MEETINGID
```

### Command Options

#### Bash Script

```text
Usage: download_bbb.sh [options] <playback_url_or_meetingId>

Options:
  -u URL    Base BigBlueButton URL
  -o DIR    Output directory (default: meetingId)
  -n NAME   Output filename (default: presentation.webm)
  -h        Show help
```

#### Python Script

```text
Usage: download_bbb.py [options] <playback_url_or_meetingId>

Options:
  -u, --url URL        Base BigBlueButton URL
  -o, --output DIR     Output directory (default: meetingId)
  -n, --name NAME      Output filename (default: presentation.webm)
  --no-merge           Download without merging
  --no-color           Disable colored output
  -h, --help           Show help
```

## How It Works

The script:

1. Extracts the meetingId from the playback URL (or uses it directly)
2. Downloads recordings from standard BBB paths:
   - `$BASE/presentation/{meetingId}/video/webcams.webm`
   - `$BASE/presentation/{meetingId}/deskshare/deskshare.webm`
3. Merges both files with `ffmpeg -c copy` (fast, no re-encode)
4. If only one file exists, uses that as the output
5. Creates output in a directory named after the meetingId

## Notes

- **Fast merging**: Uses `ffmpeg -c copy` for container copy (no re-encoding)
- **Handles missing files**: Works even if only webcam or deskshare is available
- **Default output**: Creates a directory named after the meetingId
- **Python advantages**: Better Windows support, colored output, file size reporting, cleaner error messages

## Troubleshooting

**Downloads fail?**

- Verify URLs work in your browser
- Check network access to the BBB server
- For authenticated servers, you may need to add cookie/header support

**ffmpeg not found?**

Install ffmpeg:

- **Ubuntu/Debian**: `sudo apt install ffmpeg`
- **macOS**: `brew install ffmpeg`
- **Windows**: Download from [ffmpeg.org](https://ffmpeg.org/download.html) or use `choco install ffmpeg`

**Python: requests module not found?**

```bash
pip install requests
```

(The script will fall back to urllib if requests is not available)

**Bash: curl/wget not found?**

- **Ubuntu/Debian**: `sudo apt install curl`
- **macOS**: Already included
- **Windows Git Bash**: Already included

## Contributing

Pull requests are welcome! For major changes, please open an issue first.

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Acknowledgments

Based on the manual download method from BigBlueButton documentation.
