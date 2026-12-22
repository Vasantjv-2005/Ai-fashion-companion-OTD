#!/usr/bin/env bash
# Run from a Mac with Flutter and Xcode installed. Preserve existing native work.
set -euo pipefail
cd "$(dirname "$0")"
if [[ $(uname -s) != Darwin ]]; then
  echo 'Use macOS with Xcode to prepare the iOS runner.' >&2
  exit 1
fi
if [[ ! -e ios ]]; then
  temp=$(mktemp -d)
  trap 'rm -rf -- "$temp"' EXIT
  flutter create --no-pub --platforms=ios --org com.otd --project-name fashion_companion_app "$temp/scaffold"
  plist="$temp/scaffold/ios/Runner/Info.plist"
  plutil -replace CFBundleDisplayName -string OTD "$plist"
  plutil -insert NSCameraUsageDescription -string 'Take photos of clothes for your wardrobe.' "$plist"
  plutil -insert NSPhotoLibraryUsageDescription -string 'Choose clothing photos for your wardrobe.' "$plist"
  cp -R "$temp/scaffold/ios" ios
fi
plist=ios/Runner/Info.plist
plutil -lint "$plist"
for key in CFBundleDisplayName NSCameraUsageDescription NSPhotoLibraryUsageDescription; do
  plutil -extract "$key" raw -expect string "$plist"
done
flutter pub get
