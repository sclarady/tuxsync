# TuxSync 3.11.0

* Bring your own Google client. TuxSync now signs in with a free Google client that each person makes once in their
  own Google account (about 10 minutes). A client in your own account counts as personal use, so it needs no Google
  review: Google requires a paid yearly security assessment for a single client shared by all users.
  - Welcome window: a new first step, "Choose client file…", with a link to the step-by-step guide. Sign in is
    available once a client file is loaded. The file is checked (it must be a Desktop-app client) and saved privately
    in ~/.config/cleardrive/client_secret.json.
  - Google account card: shows which client TuxSync signs in with, and a "Google client…" button to load a different
    file or stop using yours.
  - `tuxsync setup --client-secret FILE` uses the same checks and plain-words errors.
  - Release packages no longer bundle a Google client. Existing sign-ins keep working after the update: a saved
    sign-in carries the client it was made with.
* New website page, https://tuxsync.com/google-client.html, with the steps. The home page, guide and README explain it.
* Wording: two error messages now say `tuxsync reset` instead of the old `cleardrive reset`; the settings comments and
  the guide now say correctly that `guard_min` can only lower the deletion batch limit of 5.
* "Google Drive access is turned off" now explains how to enable the Drive API in your own project.
