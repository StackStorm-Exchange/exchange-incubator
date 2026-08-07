# AGENTS.md — stackstorm-plivo

Integration-specific context for anyone (human or agent) working on this pack.

## What this is

A StackStorm content pack that integrates Plivo. StackStorm integrations ship as
"packs" — a directory of `actions/` (YAML metadata + Python entry points),
`sensors/`, a `pack.yaml`, and a `config.schema.yaml`. Packs are distributed as
their own repos via StackStorm-Exchange (see the analog
`StackStorm-Exchange/stackstorm-twilio`), NOT merged into `StackStorm/st2` core.

## Structure

- `pack.yaml` - pack metadata; `ref: plivo` is the namespace for all actions/triggers.
- `config.schema.yaml` - config keys (`auth_id`, `auth_token`); `auth_token` is `secret: true`.
- `plivo.yaml.example` - copy to `/opt/stackstorm/configs/plivo.yaml`.
- `actions/send_sms.{py,yaml}` - SMS send.
- `actions/make_call.{py,yaml}` - outbound voice call.
- `actions/lookup_number.{py,yaml}` - number lookup.
- `sensors/inbound_sms_sensor.{py,yaml}` - polling sensor for inbound SMS (metadata-only fallback).
- `sensors/plivo_webhook_sensor.{py,yaml}` - real-time webhook sensor. Runs a stdlib `ThreadingHTTPServer` listener, validates the Plivo V3 signature, and dispatches `plivo.inbound_sms` (full body incl `Text`) and `plivo.inbound_call` (answers with configured XML).
- `requirements.txt` - `plivo` SDK (the webhook sensor itself uses only the stdlib).

## Plivo V3 signature (webhook sensor)

Base string = `url + "?" + <params sorted by key, each key+value concatenated, no separators> + "." + nonce` (empty params: `url + "." + nonce`). Signature = `base64(HMAC-SHA256(auth_token, base))`. Compare against header `X-Plivo-Signature-Ma-V3` (fallback `X-Plivo-Signature-V3`); nonce header `X-Plivo-Signature-V3-Nonce`. `url` must equal `webhook_public_url` exactly (the URL Plivo posts to). Confirmed live: real Plivo inbound SMS validated end to end.

## Conventions

- Actions subclass `st2common.runners.base_action.Action`; the Plivo client is
  built in `__init__` from `self.config`. Sensors subclass
  `st2reactor.sensor.base.PollingSensor`.
- Secrets come from pack config (`auth_id` / `auth_token`) — never hardcode.
- No inline code comments (house style for this OSS program).
- Plivo console links use `cx.plivo.com`, never `console.plivo.com`.

## Plivo contract facts

- Send SMS: `client.messages.create(src, dst, text, ...)` → `POST Message/`,
  HTTP **202** (queued, not delivered). Multiple `dst` joined with `<`.
- Make call: `client.calls.create(from_, to_, answer_url, ...)` → `POST Call/`,
  HTTP **201** (fired, not answered). Returns `request_uuid`.
- Lookup: `client.lookup.get(number, info_type='carrier')` → separate host
  `lookup.plivo.com/v1/Number/...`, NOT `api.plivo.com`.
- Inbound SMS: the message list/detail API does NOT return the body text. The
  polling sensor emits metadata only. For the body/`Text` in real time use the
  `PlivoWebhookSensor` (point the number's Message URL at its listener).

## Testing (still needs a live run)

Register the pack (`st2 pack install file:///...` or copy into
`/opt/stackstorm/packs/plivo`), set real credentials in the config, then:
`st2 run plivo.send_sms src=+1... dst=+1... text=hello`. NEEDS a live Plivo
account plus screenshots to confirm end to end.
