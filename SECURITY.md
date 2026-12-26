# Security policy

ZBT-2 Light is a small open-source project. This page says how to report a vulnerability and what you can expect in return.

## Supported versions

| Version | Security fixes |
|---|---|
| Latest release | Yes |
| Older releases | No. Please update to the latest release first. |

Fixes are published as a new release. There are no backports to older versions.

## Report a vulnerability

Please do not report security problems in a public issue, discussion or pull request.

Report them privately through GitHub: open the **Security** tab of this repository and select **Report a vulnerability**, or go directly to <https://github.com/getbananalabs/zbt2-light/security/advisories/new>. Only you and the administrators of this repository can see the report.

If you cannot use GitHub's form, open an issue titled "Security contact" with no details, and I will reply with a private way to reach me.

## What to include

- The version of ZBT-2 Light and of Home Assistant, and how you installed it (HACS or manually).
- The ZHA radio type and the firmware version of the adapter, from its device page in Home Assistant.
- What an attacker needs: for example a Home Assistant user account, admin rights, access to the local network, or the ability to change a file.
- The steps to reproduce it, what happens, and what you expected to happen.
- A diagnostics file, if it helps. It does not contain the serial number of the adapter or the name of your light. Home Assistant adds its own version, your time zone, details of your system and the list of your custom integrations. Remove anything else you do not want to share.
- Whether you plan to publish your findings, and when.

## What to expect

This is a small project, so these targets are deliberately modest:

| Step | Target |
|---|---|
| Acknowledgment of your report | Within 7 days |
| First assessment: in scope or not, and how serious | Within 14 days |
| Fix for a confirmed issue that affects Zigbee or lets someone do what their role should not allow | Within 30 days, in a new release |
| Fix for other confirmed issues | In the next regular release |
| Status updates until the report is closed | At least every 14 days |

If you have not heard back within 7 days, please add a comment to your report.

## Scope

In scope:

- The integration in `custom_components/zbt2_light`.
- The blueprints in `blueprints/`.
- The GitHub Actions workflows and the release process of this repository.

Examples of what I want to hear about:

- The integration sends anything to the adapter other than a color.
- A way to disturb the Zigbee network through the light, for example by making it send more often than the documented limit of two commands per second.
- Data in diagnostics or logs that should not be there.
- A way for a Home Assistant user without admin rights to change the settings of the integration.
- A workflow that gives untrusted code write access to the repository, its issues or its releases.

Out of scope here, please report these to the project concerned:

- Home Assistant and ZHA: <https://www.home-assistant.io/security>
- bellows, the library ZHA uses for the adapter: <https://github.com/zigpy/bellows>
- The firmware of Home Assistant Connect ZBT-2: <https://github.com/NabuCasa/silabs-firmware-builder>
- HACS: <https://github.com/hacs/integration/security>

Also out of scope:

- Attacks that need admin rights in Home Assistant, shell or file access to the Home Assistant host, or physical access to the adapter. Each of these already gives full control over Home Assistant or the adapter.
- Any Home Assistant user who can control lights can control this light. That is how Home Assistant permissions work for every light.
- The documented behavior of the light, such as effects that blink.

## Disclosure

- I follow coordinated disclosure and agree on a publication date with you. By default, details are published when the fix is released, and at most 90 days after your report. If the issue is already public or being exploited, I publish sooner.
- Each confirmed vulnerability gets a GitHub security advisory that names the affected and fixed versions. When an issue warrants it, I request a CVE through GitHub.
- I credit you in the advisory, unless you prefer not to be named.
- There is no bug bounty.
