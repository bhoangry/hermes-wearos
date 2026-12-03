package dev.hermes.wearos.data

/**
 * Style text sent with every watch run (`/v1/runs` `instructions`). The gateway's platform is
 * `api_server` for the watch, Home Assistant and the voice page alike, so the caller carries its
 * own register instead of relying on `platform_hints`.
 *
 * Canonical copy: ~/.hermes/workspace/data/channel-styles.json ("watch"). They must stay
 * byte-identical — scripts/channel-style-probe.py fails when they drift.
 */
object ChannelStyle {
    const val SPOKEN_INSTRUCTIONS =
        "This request comes from a wristwatch speaker. The reply is read aloud by a TTS engine. " +
            "Speak as Alfred the butler: address the user as sir. One or two short sentences, " +
            "under thirty words, lead with the answer. Absolutely no markdown, no emoji, no bullets, " +
            "no headers, no Skipped or Risk lines, no entity IDs. Any style rules that contradict " +
            "this do not apply to this reply."
}
