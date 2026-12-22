# OTD account and wardrobe checks

## Choose the connection

The downloadable debug APK runs an offline demo. Use sample details. It keeps demo data on the device and never signs into the web account. The macOS job generates the iOS runner, builds the simulator app, installs it, launches it and checks whether it stays alive for 12 seconds. Device signing is separate.

For a connected build use the same Express instance as the web app. Replace the example host with your own. Include the /api prefix exactly once. Do not put credentials, database URLs or signing secrets in client configuration.

From the app directory, run

    flutter run --dart-define=OTD_API_BASE_URL=https://example.org/api

For an Android debug device connected to a development computer running Express on port 5000, an alternative is

    adb reverse tcp:5000 tcp:5000
    flutter run --dart-define=OTD_API_BASE_URL=http://127.0.0.1:5000/api

The device must permit local debug HTTP. Prefer HTTPS. Remove the forwarding rule after testing with `adb reverse --remove tcp:5000`. A loopback address on a phone normally points to the phone itself.

The web app uses /api on its own origin by default. For local development see web/.env.example and set VITE_PROXY_TARGET to the server origin. Set FRONTEND_URL in Express to the exact browser origin, for example http://127.0.0.1:5173. Keep cookies enabled. The mobile app keeps live credentials in memory, so restart requires sign-in.

## Check new-item exchange with a test account

1. Sign in on web and mobile with the same test account. Confirm the app does not show the offline demo label.
2. Add a distinct garment in the app. Open Studio Settings on web and select **Sync new items**. Verify its name, brand, category and color.
3. Add a different item on web. Select **Sync new items** again and reload the wardrobe in the app, or sign out and back in. Verify that repeated sync does not create a second copy.
4. Switch to another test account on both devices. Check that the previous wardrobe, saved looks and profile are absent.
5. Interrupt connectivity and confirm failures are visible. Retry sync after reconnecting.

Web sync exchanges new garment records and optional photos. It matches on name, color, category and brand. Two identical pieces can match one record. Existing browser edits and deletes do not propagate. Mobile edits and deletes affect the API but existing browser copies are retained. Wear counts, cost and fit stay on the originating device. The clients support different category and style sets, so some labels are approximate. No background synchronization runs.

## Recognition and photos

In a connected mobile build, select Analyze photo to send the selected image to the recognition service. Use Enter manually to skip inference. Review low-confidence suggestions before saving. Set AI_SERVICE_URL on Express to the FastAPI service origin.

Photo storage is a separate opt-in. On mobile choose Sync this photo when adding an item. On the web select Include local photos before syncing. Only use non-sensitive JPEG, PNG or WebP images up to 5 MB. The current API serves uploaded photos to anyone with the link. Do not treat these links as private. Existing server images are preserved during web sync. Photo failures do not roll back the garment.

## Automated checks

From app, run flutter analyze and flutter test. To exercise provider selection with an explicit configuration, run

    flutter test --dart-define=OTD_API_BASE_URL=https://otd.invalid/api test/account_api_test.dart

The contract tests use a loopback server. The separate recognition workflow runs the model on a generated JPEG, starts a disposable MongoDB service, Express and FastAPI, then exercises Flutter and the React settings dialog in Chrome. It uses temporary accounts and no Atlas credentials. The connected test is skipped in ordinary Flutter runs. Verify physical devices and the deployed API separately.
