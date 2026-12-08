# Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

The [Windows release workflow](https://github.com/Lesserkuma/FlashGBX/blob/master/.github/workflows/build-windows.yaml) builds FlashGBX from source on GitHub Actions. Once the production certificate is available, SignPath will sign the launcher used in both packages and the Setup executable. The certificate will identify **SignPath Foundation** as the publisher. Published FlashGBX launchers and installers are currently unsigned.

## Team roles

- [Lesserkuma](https://github.com/Lesserkuma) maintains the source code, commits changes, and reviews contributions.
- [Lesserkuma](https://github.com/Lesserkuma) manually approves production signing requests.

## Privacy

FlashGBX only sends data over the network when you request it. Optional update checks contact GitHub and can be turned off in the application menu. [GitHub Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)
