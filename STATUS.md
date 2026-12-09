# Hermes Wear OS watch app — state as of 2026-12-02

Pick this up in its own Discord thread. Nothing here touches the car voice page.

## Where it stands

- Fork: `bhoangry/hermes-wearos` (upstream `borealBytes/hermes-wearos` wired as remote `upstream`).
  Local clone: `~/.hermes/workspace/hermes-wearos`.
- Review verdict: bones good. Pairing is properly built (gateway-minted 6-digit codes, 300 s TTL,
  hashed at rest, 256-bit device secret, constant-time token compare, device bound to one tailnet
  node, revoke). 177/180 plugin tests pass locally; the 3 failures are plugin-path assumptions.
- Emulator proof (Wear OS 5 x86_64, AVD `hermeswear34`, 454x454): debug APK answered through our
  gateway in 1.6 s. Base URL must include the profile path — `http://192.168.1.226:8642/p/voice` —
  and the token is the voice profile's `API_SERVER_KEY`. Debug-only broadcast `tailnet_on off`
  bypasses tsnet for LAN testing.
- The shipped release APK refuses LAN entirely ("the tunnel IS the transport") and its first run
  needs the gateway plugin for pairing.

## The open decision (updated 2026-12-02 21:45 — the scanner no longer blocks)

~~Installing the gateway plugin blocked on Hermes's own scanner~~ — re-checked on Hermes 0.23.2:
`hermes plugins validate hermes-plugin/ --install-deps` PASSES with 3 cautions only (a printed
`sudo tailscale set` hint at `__init__.py:1390`, two "sudo-style" JS comments in
`desktop/plugin.js`), and `hermes plugins doctor hermes-plugin` imports + registers the plugin
against the live runtime (3 tools, 1 hook). Nothing is refused at install time anymore.

So pruning is no longer needed to unblock anything. Voice-out is now a product choice, not a gate:
`voiceout.py` is the speech-out path and `tts_provider.py` (the desktop TTS dropdown entry) rides
it, but its only engines are `tts_air` + `align_parakeet` — delete those two and the watch never
talks. Keep them, or prune and add a small engine (Piper) later.

Council's "prove it on a throwaway gateway" step is harder than it read: one gateway per host
serves every profile, `--force` still refuses because profile discovery is anchored to
`~/.hermes/profiles` regardless of `HERMES_HOME`, and `gateway.multiplex_profiles: false` is
retired. A real throwaway needs Docker or a `wear-demo` profile on the live gateway (which is
what CONTRIBUTING.md prescribes anyway).

## Tailscale

- OAuth client now has `auth_keys` write; minting a `tag:wear` one-use key returned 200 and was
  deleted. So the plugin can mint per-pairing keys itself once installed.
- Gateway FQDN: `alfred.meteor-pence.ts.net`; `http://alfred.meteor-pence.ts.net:8642/p/voice`
  answers 200 from inside the tailnet.

## Next steps, in order

1. ~~Read the 54 "execution" MEDIUM findings~~ — moot, the scanner passes now.
2. ~~Prune the fork~~ — not needed to unblock. Voice-out stays until there's a product reason.
3. ~~Throwaway gateway~~ — impossible on this host (one gateway serves every profile).
4. **DONE 2026-12-02: paired and answering on Bryan's Pixel Watch 5** (`voice` profile,
   plugin installed there, funnel up, tsnet node `voice-watch-1`). Ask proof: "what is 12 times 12"
   → "One hundred forty-four, sir." in ~2 s.
5. Loose ends: two stale `voice-watch*` node rows in the admin console (the OAuth client lacks
   devices:core:write, so `watch devices --revoke` can't delete nodes — prune by hand);
   voice-out is untested on the watch (mic + speaker).
6. **FOOTGUN, hit and repaired 2026-12-02:** `watch devices --revoke` ROTATES the profile's
   API_SERVER_KEY. `hermes_conversation` in HA stores voice's old key in
   `/config/.storage/core.config_entries` (data.api_key), so two revokes silently 401'd the
   Echo-Dot voice assistant. Repaired by writing HA's stored key back into
   `profiles/voice/.env` (gateway re-reads .env live — `/p/voice/v1/models` 200) and pushing the
   same key to the watch with `-e set_agent_key voice=<key>`. Anything else holding voice's key
   must be re-pushed after any future revoke.
7. Real watch is on adb as `adb-66231WRDQW2JZS-1LyzhQ._adb-tls-connect._tcp` — the port rotates,
   reconnect by mDNS name, not IP:PORT.

## Known unknowns

- Mic and speaker are untested (headless emulator has no audio).
- The stock pairing UI is fiddly at 454 px; some of the "UX wasn't great" may be the screen.
- Whether the watch's own tsnet node costs meaningful battery.
