# MS114 functional test suite (yas): parked

- Repository: https://github.com/nashtech-garage/yas, pinned commit 179e813.
- That commit follows an incomplete Spring Boot 4 upgrade (#1307): checkout, orders, stock and cash-on-delivery payment fail on the original. Moving the pin to 7454ad28 (the last commit before the upgrade) has been proposed.
- `suite/` is a draft written against 179e813 and has no passing baseline. `startup/build-fixes.patch` holds the local build fixes; `startup/media-images/` (not committed) is a copy of the repository's sample images used by the media service.
