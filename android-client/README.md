# AM NOVARA Android Client

A native Kotlin + Jetpack Compose client scaffold for the NOVARA HTTP inference server.

## Build

Open this `android-client` directory in Android Studio with JDK 17 and Android SDK 35. Let Gradle sync, then build the debug APK from the IDE. A Gradle wrapper is not checked in yet.

## Connect

Enter the base URL of a running NOVARA server. The app sends structured multi-turn messages to `POST /v1/chat/messages` and reads Server-Sent Events incrementally. If the server requires bearer authentication, enter the key for the current app session; it is not persisted.

Use HTTPS for network connections. The manifest disables cleartext HTTP by default. A same-device local deployment can use an HTTPS reverse proxy or a debug-only network-security override created locally; do not ship cleartext exceptions or a long-lived server key in a release APK.

## Local memory

Memory is disabled by default. The user must enable the explicit consent switch and press Save Memory. This invokes the server's local-only memory endpoint. It is not available on remote bearer-auth deployments because the current API does not provide per-user account identity. Never store passwords, authentication tokens, or other secrets.

## Verification status

This source project has not yet been built by Android Gradle, installed on an emulator, or tested on a physical device. The Python CI suite does not verify Android compilation or device networking.
