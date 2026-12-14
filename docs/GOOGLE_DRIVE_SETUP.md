# Google Drive connection setup

The repository now contains an optional uploader for the finished MP4, artwork, narration WAV, and SRT captions. It uses Google's official Drive API and OAuth; it does not use a third-party file host.

## One-time setup (not yet completed)

1. In Google Cloud Console, create or select a project and enable the Google Drive API.
2. Configure the OAuth consent screen for the account that owns the destination Drive folder.
3. Create an OAuth client of type **Desktop app**. Keep its client ID and client secret private.
4. Complete the installed-app OAuth authorization flow for the scope `https://www.googleapis.com/auth/drive.file` and obtain a refresh token. Do not paste credentials into chat or commit them to this repository.
5. Create a destination folder in Google Drive and copy its folder ID from the folder URL.
6. In the GitHub repository, open Settings → Secrets and variables → Actions → New repository secret. Add:
   - `GOOGLE_CLIENT_ID`
   - `GOOGLE_CLIENT_SECRET`
   - `GOOGLE_REFRESH_TOKEN`
   - `GOOGLE_DRIVE_FOLDER_ID`

Once all four secrets exist, future approved-video production runs upload the MP4 and companion files into that folder. If credentials are absent, the upload step safely skips and the normal GitHub artifact remains available. Same-named files in the destination folder are updated rather than duplicated.

## Security and cost

- OAuth tokens are read only from GitHub Actions Secrets and are never written into the repository.
- The uploader requests the limited `drive.file` scope.
- Google Drive API use and storage remain subject to Google's account quotas and 15 GB free storage limit.
- No billing account or paid service should be enabled for this project. Stop if Google Cloud requires billing to proceed.
- The uploader is implemented and has local validation tests; a live upload has not yet been tested because the user OAuth credentials have not been configured.
