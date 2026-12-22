#!/bin/sh
# Wrap dist/tapecut into an AppImage. Usage: packaging/appimage.sh OUTPUT
set -eu
out=$1
app=build/tapecut.AppDir
rm -rf "$app"
mkdir -p "$app/usr/lib"
cp -a dist/tapecut "$app/usr/lib/tapecut"
cat > "$app/AppRun" <<'RUN'
#!/bin/sh
exec "$(dirname "$(readlink -f "$0")")/usr/lib/tapecut/tapecut" "$@"
RUN
chmod +x "$app/AppRun"
cat > "$app/tapecut.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=tapecut
Comment=Split digitised home tapes by date
Exec=tapecut
Icon=tapecut
Categories=AudioVideo;Video;
Terminal=false
DESKTOP
cp packaging/tapecut.svg "$app/tapecut.svg"
tool=build/appimagetool
curl -fsSL -o "$tool" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x "$tool"
ARCH=x86_64 "$tool" --appimage-extract-and-run "$app" "$out"
