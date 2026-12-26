Change the password from the interface, and a layout that follows the window.

- Docker: change the password in Settings. It replaces `TAPECUT_PASSWORD`; delete
  `password.json` in the data folder and restart to go back to the variable.
- A tall window shows the video full width, with the list of days below.
- The tape list can be resized: drag its edge, or use the arrow keys.
- Folder names of same-named tapes sit on their own line.

Projects and settings from 1.2.x are kept.

The desktop packages are not signed: see the user guide for the first start. Check the
segments before relying on them.

They include unmodified GPL builds of FFmpeg 8.1 or later, from
https://github.com/BtbN/FFmpeg-Builds (Windows, Linux) and https://ffmpeg.martin-riedl.de
(macOS). `FFMPEG.txt` inside each package gives the exact version and download address;
sources are at https://ffmpeg.org/releases/.
