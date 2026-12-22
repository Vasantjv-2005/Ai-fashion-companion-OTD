# OTD account and wardrobe checks

## Choose the connection

The downloadable debug APK runs an offline demo. Use sample details. It keeps demo data on the device and never signs into the web account. The macOS job generates the iOS runner, builds the simulator app, installs it, launches it and checks whether it stays alive for 12 seconds. Device signing is separate.

To reproduce the simulator build on a Mac with Xcode and Flutter 3.47.7, run these commands from the app directory.

    bash prepare_ios.sh
    flutter build ios --simulator --debug

The script generates a missing ios directory, sets the display name and adds camera and photo library descriptions. It validates an existing runner without replacing it. The branch stores the setup script. Generated Xcode files are local to each checkout. A physical iPhone or TestFlight build needs a registered app identifier and an Apple signing team.

For a connected build use the same Express instance as the web app. Replace the example host with your own. Include the /api prefix exactly once. Do not put credentials, database URLs or signing secrets in client configuration.

From the app directory, run

    flutter run --dart-define=OTD_API_BASE_URL=https://example.org/api

For an Android debug device connected to a development computer running Express on port 5000, an alternative is

    adb reverse tcp:5000 tcp:5000
    flutter run --dart-define=OTD_API_BASE_URL=http://127.0.0.1:5000/api

The device must permit local debug HTTP. Prefer HTTPS. Remove the forwarding rule after testing with `adb reverse --remove tcp:5000`. A loopback address on a phone normally points to the phone itself.

The web app uses /api on its own origin by default. For local development see web/.env.example and set VITE_PROXY_TARGET to the server origin. Set FRONTEND_URL in Express to the exact browser origin, for example http://127.0.0.1:5173. Keep cookies enabled. The mobile app keeps live credentials in memory, so restart requires sign-in.

## Check wardrobe sync with a test account

1. Sign in on web and mobile with the same test account. Confirm the app does not show the offline demo label.
2. Add a distinct garment in the app. Open Studio Settings on web and select **Sync wardrobe**. Verify its name, brand, category and color.
3. Add a different item on web. Select **Sync wardrobe** again and pull down on the Flutter wardrobe to refresh. Verify that repeated sync does not create a second copy.
4. Rename the garment on web and sync. Pull down on mobile and check the name. Edit it on mobile and sync on web to see that change.
5. Remove the test item on web. At the next sync cancel the account deletion and verify the garment returns. Repeat with confirmation, then refresh mobile to check removal.
6. Switch to another test account on both devices. Check that the previous wardrobe, saved looks and profile are absent.
7. Interrupt connectivity and confirm failures are visible. Retry sync after reconnecting.

Sync runs when selected in Studio Settings. New items are matched on name, color, category and brand. Similar local pieces stay separate from an existing account record to avoid attaching photos or edits to the wrong garment. Name, color, brand, category, season and formality edits are shared. Archiving stays local. Account changes are pulled on sync, including deletions.

If an edited account record changed elsewhere before sync, the browser keeps a separate garment labeled (local copy). Review it and apply the desired changes to the account item manually. A conflicting deletion is skipped. The comparison uses the server timestamp at fetch time. Another write between the check and the request can still win. Avoid simultaneous edits. Wait for sync to finish before switching accounts or resetting storage.

Wear counts, cost and fit stay on the originating device. The clients support different category and style sets, so some labels are approximate. No background synchronization runs.

## Recognition and photos

In a connected mobile build, select Analyze photo to send the selected image to the recognition service. Use Enter manually to skip inference. Review low-confidence suggestions before saving. Set AI_SERVICE_URL on Express to the FastAPI service origin.

Photo storage is a separate opt-in. On mobile choose Sync this photo when adding an item. On the web select Include local photos before syncing. Only use non-sensitive JPEG, PNG or WebP images up to 5 MB. The current API serves uploaded photos to anyone with the link. Do not treat these links as private. Existing server images are preserved during web sync. Photo failures do not roll back the garment.

## Automated checks

From app, run flutter analyze and flutter test. To exercise provider selection with an explicit configuration, run

    flutter test --dart-define=OTD_API_BASE_URL=https://otd.invalid/api test/account_api_test.dart

The contract tests use a loopback server. The separate recognition workflow runs the model on a generated JPEG, starts a disposable MongoDB service, Express and FastAPI, then exercises Flutter and the React settings dialog in Chrome. The browser check covers photo consent, retrieval, simultaneous edits, cancellation and confirmed deletion in isolated sessions. It uses temporary accounts and no Atlas credentials. The connected test is skipped in ordinary Flutter runs. Verify physical devices and the deployed API separately.

## Manual checks after the automated builds pass

Use a disposable account and sample photos. Record the commit, device or simulator, OS, viewport, text size and demo or connected mode for each run. Mark each item pass, fail or blocked. For a failure include the exact action and what appeared instead. Remove personal details from screenshots.

### Offline Android demo and iOS simulator

- [ ] Open the app after a clean install. Check the demo label and use fictional details. At larger text sizes confirm the controls remain readable and tappable.
- [ ] In onboarding, set a height different from the default. Advance, go back and confirm it remains selected. Complete all three steps once. Reopen the profile and verify measurements and style choices.
- [ ] In Home, test a long name, switch themes and open settings. Open two different recent looks in turn. Compare each result with the tapped look.
- [ ] In the closet, add a sample photo. Deny camera access once, then retry using the gallery. Search by color and brand together. Apply an incompatible formality filter, clear it and switch to grouped view. Check that one-piece garments appear.
- [ ] Plan a look from a top and bottom without shoes. Check that neither piece is duplicated. With more than one combination available, try another and compare the garments.
- [ ] Open Stylist. Ask to swap shoes when there is no matching pair. Use the add shortcut and return. Send another request, immediately start a new chat and check that no old reply appears. Check that the keyboard leaves the input visible.
- [ ] Save a look and relaunch. Confirm the saved list and profile belong to the intended account. Verify that signing out removes access to the account screens.

### Browser and connected builds

- [ ] Repeat onboarding and profile editing at 360 px and desktop width. A blank name should return focus to the name field. A valid name should still be visible after closing and reopening the profile.
- [ ] Complete the account exchange checks above using a connected build. Check that declining photo upload preserves the garment metadata. Test lost connectivity and retry after reconnecting.
- [ ] With two sessions open, edit the same garment in each before syncing. Sync one session and then the other. Verify the second session shows a local copy and the account holds the first change.

### Scope of the demo

The downloadable APK runs offline. Flutter weather, venue and community data are samples. The planner and Stylist use local rules. The planner score measures formality fit, so it cannot predict whether someone will like an outfit. Try-on provides a layered 2D preview. FashionCLIP recognition is a separate connected feature. Profile preferences start locally. Name and palette can be transferred manually. Verify live account data against an approved HTTPS deployment before release. The iOS simulator launch check covers startup only. A signed build on a physical iPhone still needs testing.


## Profile and saved look transfers

Use an authenticated connected build and the same account on both devices. Deploy the Outfit model change with the API before trying merges. Older documents without saved status are excluded.

1. Open Saved on web or Settings on mobile. Upload profile replaces the account display name and color palette. Load profile replaces those two local fields. Check that measurements and avatar selections stay unchanged.
2. Sync the web wardrobe first. Save a look made from account garments. Merge saved looks on the originating device, then refresh the other wardrobe and merge there. Repeat and check for zero additions.
3. Merge adds titles, garment references and basic occasions. Custom occasion labels may map to other or casual. It does not copy scores, favorite flags or full styling notes. Looks with missing pieces or unsupported titles can be skipped. Rebuild local looks with synced garments if IDs changed.
4. Removing a local bookmark does not remove the remote copy. Merging can restore it. Avoid simultaneous merges from two devices because the API does not enforce unique combinations.
5. In demo mode reset the wardrobe and looks. Check that profiles and photos remain and that connected accounts still have their wardrobe and saved looks.
