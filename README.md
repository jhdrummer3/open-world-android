# Open World for Android and Windows

Primary owners: Carol Weeks and Joshua Hildebrand.

An accessible driving and life game for blind and sighted players.
Start with $50,000 minimum cash ($50,467.49 after starter grant), your own SkyRunner Prop Plane, a full-size kitchen with a Coffee Pot and Fridge and a Biometric Fingerprint Smart Lock on every home front door, Mall & grocery shopping, Fighting & Combat, and 160 seamless constant stereo soundscapes & realistic effects.
It is the Android version of [Open World](https://github.com/sona-groop/open-world).

## New in 2.8.0

Notifications, friend requests and a list of everyone who joined, a daily streak ($6,000 each day you play), pregnancy (traditional 9 months or quick 9 days) with doctor appointments, cravings and baby names, build your own home or farm, an animal shelter with groomer, vet and pet store ($800 every time you care for your pet), a daily routine, and real everyday neighborhood sounds.

## Install on Windows

1. Download OpenWorld-Setup.exe from the [latest release](../../releases/latest) and run it. It installs for your user only, with Start menu and desktop shortcuts.
2. Or download OpenWorld-Windows.zip, unzip it, and run OpenWorld.exe.

It works with NVDA, JAWS and Narrator. When a screen reader is running, it reads the game's messages and the game's own voice starts off.

## Install on Android

1. On your phone, download OpenWorld.apk from the [latest release](../../releases/latest).
2. Open the file. If Android asks, allow your browser to install apps.
3. Open the game called Open World. It needs Android 8 or newer.

The Help screen in the game explains how to play.

## Build

    cd android && nix-shell sdk.nix --run ./build.sh

This makes android/build/OpenWorld.apk. Updates only install over an older copy if they are signed with the same key, which is not in this repository.

## Build for Windows

    nix-shell -p curl unzip zip nsis imagemagick --run windows/build.sh

This makes windows/build/OpenWorld-Setup.exe and OpenWorld-Windows.zip from the same game in www/.

## Test

    tests/run.sh

## License

GNU AGPL version 3 or later. Sound credits are in www/sounds/SOURCES.md.
