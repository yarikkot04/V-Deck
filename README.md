# V-Deck

**V-Deck** is a modern, desktop application for downloading, managing, and playing YouTube videos offline. Built with Python and PyQt6, it serves as a personal video vault with a seamless user experience.

![V-Deck Main Interface](img/interface.png)
*The main interface showing the library and video player.*

## Features

### Smart Downloader
* **Multiple Formats:** Choose between **Best Quality (Auto)**, **1080p (MP4)**, or **Audio Only (MP3)**.
* **Drag & Drop:** Simply drag a YouTube URL from your browser into the app to start processing.
* **Clipboard Monitor:** Optional auto-detection of YouTube links copied to your clipboard.
* **Background Processing:** Downloads run in separate threads, keeping the UI responsive.

### Built-in Player
* **Integrated Playback:** Watch your downloaded videos immediately without leaving the app.
* **Playback Controls:** Play/Pause, Volume slider, and **Speed Control** (x1.0, x1.25, x1.5, x2.0).
* **Fullscreen Mode:** Double-click the video area to toggle fullscreen.

### Library Management
* **Local Database:** Uses SQLite to persistently store your video history and metadata.
* **Visual Library:** Displays video thumbnails, titles, and duration.
* **File Management:** Open the download folder or delete files directly from the app interface.

## Screenshots

| Browser Integration |
|:---:|
| ![Browser Integration](img/browser_integration.png)
| *Easy Drag & Drop from browser*

| Successful Download 
|:---:|
| ![Success Notification](img/success_notification.png) |
| *Instant notifications upon completion* |

| Player & Library
|:---:|
| ![Player View](img/player_view.png)
| *Clean playback interface with speed controls*



## Tech Stack

* **Language:** Python 3.10+
* **GUI Framework:** PyQt6 (Qt Multimedia, Qt Widgets)
* **Core Logic:** yt-dlp (YouTube data extraction and downloading)
* **Database:** SQLite3
* **Styling:** Custom CSS (QSS) for Dark Mode

## Installation & Setup

1.  **Clone the repository**
    ```bash
    git clone [https://github.com/your-username/v-deck.git](https://github.com/your-username/v-deck.git)
    cd v-deck
    ```

2.  **Create a virtual environment (Recommended)**
    ```bash
    python -m venv venv
    # Windows:
    venv\Scripts\activate
    # Linux/Mac:
    source venv/bin/activate
    ```

3.  **Install dependencies**
    ```bash
    pip install PyQt6 yt-dlp
    ```
    *Note: For 1080p video merging and MP3 conversion, [FFmpeg](https://ffmpeg.org/) must be installed on your system.*

4.  **Run the application**
    ```bash
    python vdeck.py
    ```

## Troubleshooting

**"Temporary failure in name resolution"**
If you see a network error (as shown in the screenshots), please check:
1.  Your internet connection.
2.  DNS settings (try flushing DNS or restarting the network service).
3.  VPN/Proxy configurations that might block YouTube requests.
