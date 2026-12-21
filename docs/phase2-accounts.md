# OTD account and wardrobe checks

## Choose the connection

The downloadable debug APK runs an offline demo. Use sample details. It keeps demo data on the device and never signs into the web account. The simulator build checks compilation only.

For a connected build use the same Express instance as the web app. Replace the example host with your own. Include the /api prefix exactly once. Do not put credentials, database URLs or signing secrets in client configuration.

From the app directory, run

    flutter run --dart-define=OTD_API_BASE_URL=https://example.org/api

For an Android debug device connected to a development computer running Express on port 5000, an alternative is

    adb reverse tcp:5000 tcp:5000
    flutter run --dart-define=OTD_API_BASE_URL=http://127.0.0.1:5000/api

The device must permit local debug HTTP. Prefer HTTPS. Remove the forwarding rule after testing with `adb reverse --remove tcp:5000`. A loopback address on a phone normally points to the phone itself.

The web app uses /api on its own origin by default. For local development see web/.env.example and set VITE_PROXY_TARGET to the server origin. Keep cookies enabled. The mobile app keeps live credentials in memory, so restart requires sign-in.

## Check new-item exchange with a test account

1. Sign in on web and mobile with the same test account. Confirm the app does not show the offline demo label.
2. Add a distinct garment in the app. Open Studio Settings on web and select **Sync new items**. Verify its name, brand, category and color.
3. Add a different item on web. Select **Sync new items** again and reload the wardrobe in the app, or sign out and back in. Verify that repeated sync does not create a second copy.
4. Switch to another test account on both devices. Check that the previous wardrobe, saved looks and profile are absent.
5. Interrupt connectivity and confirm failures are visible. Retry sync after reconnecting.

Web sync exchanges new metadata only. It matches on name, color, category and brand. Two identical pieces can match one record. Existing browser edits and deletes do not propagate. Mobile edits and deletes affect the API but existing browser copies are retained. New photos, wear counts, cost and fit stay on the originating device. The clients support different category and style sets, so some labels are approximate. No background synchronization runs.

## Automated checks

From app, run flutter analyze and flutter test. To exercise provider selection with an explicit configuration, run

    flutter test --dart-define=OTD_API_BASE_URL=https://otd.invalid/api test/account_api_test.dart

The tests use a loopback server. They do not check a deployed server, MongoDB Atlas, FashionCLIP or real devices.
