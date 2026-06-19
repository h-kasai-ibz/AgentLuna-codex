# ADR 0007 - Android Kiosk Mode

## Decision

Implement keep-awake in Expo and document Lock Task / device-owner provisioning
for the final Android hardware.

## Rationale

Expo can keep the screen awake immediately. True kiosk hardening requires Android
management APIs that must be provisioned on the target device.

## Consequences

- Phase 6 cannot be fully accepted without physical device provisioning.
- The app remains useful in manual/dev mode before Lock Task is enabled.
