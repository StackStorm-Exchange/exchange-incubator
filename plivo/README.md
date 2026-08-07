# Plivo Integration Pack

StackStorm content pack for integrating with [Plivo](https://www.plivo.com/) — send SMS, place voice calls, look up numbers, and react to inbound SMS.

This pack mirrors the structure of the official
[stackstorm-twilio](https://github.com/StackStorm-Exchange/stackstorm-twilio)
pack so it feels familiar to anyone who has used the Twilio pack.

## Get your credentials

Create an account and grab your Auth ID / Auth Token from the Plivo console at
[cx.plivo.com](https://cx.plivo.com/?utm_source=github&utm_medium=oss&utm_campaign=stackstorm-plivo).

## Configuration

Copy the example configuration in [plivo.yaml.example](./plivo.yaml.example) to
`/opt/stackstorm/configs/plivo.yaml` and edit as required.

It must contain:

* `auth_id` - Your Plivo Auth ID (HTTP Basic username).
* `auth_token` - Your Plivo Auth Token (HTTP Basic password, stored as a secret).

You can also use dynamic values from the datastore. See the
[docs](https://docs.stackstorm.com/reference/pack_configs.html) for more info.

**Note**: When modifying the configuration in `/opt/stackstorm/configs/`,
remember to tell StackStorm to load the new values with
`st2ctl reload --register-configs`.

## Actions

* `plivo.send_sms` - Send an SMS via `POST Message/`. Success is HTTP 202
  (message *queued*, not yet delivered); returns the `message_uuid` list.
  Multiple recipients are joined in `dst` with the `<` character.
* `plivo.make_call` - Place an outbound voice call via `POST Call/`. Success is
  HTTP 201 (call *fired*, not yet answered); returns the `request_uuid`. On
  answer, Plivo fetches `answer_url` for the call-flow XML.
* `plivo.lookup_number` - Look up a number's carrier / line type via the Lookup
  API (separate host `lookup.plivo.com`). Returns country, format, and carrier
  details.

## Sensors

### `PlivoWebhookSensor` (recommended, real time, full payload)

Runs a small HTTP listener that receives Plivo's inbound webhooks the moment a
message or call arrives, validates the `X-Plivo-Signature-Ma-V3` signature
(falling back to `X-Plivo-Signature-V3`), and dispatches:

* `plivo.inbound_sms` - full body **including `Text`**, plus `From`, `To`,
  `MessageUUID`, `Type`.
* `plivo.inbound_call` - full body (`From`, `To`, `CallUUID`, `Direction`,
  `Event`). The listener answers the call with the XML in `call_answer_xml`
  (default a short `<Speak>`), so inbound calls are answered even before a rule
  runs.

Point your Plivo number's **Message URL** and **Answer URL** at
`https://<public-host><webhook_path>` (the listener needs to be reachable from
Plivo — put it behind a reverse proxy or tunnel). Set `webhook_public_url` to
that exact URL; the signature is computed over it, so it must match byte for
byte. Config keys: `webhook_host`, `webhook_port`, `webhook_path`,
`webhook_public_url`, `validate_signature`, `call_answer_xml`.

Example rule reacting to an inbound SMS:

```yaml
---
name: reply_to_inbound_sms
pack: plivo
enabled: true
trigger:
  type: plivo.inbound_sms
action:
  ref: plivo.send_sms
  parameters:
    src: "{{ trigger.To }}"
    dst: "{{ trigger.From }}"
    text: "You said: {{ trigger.Text }}"
```

### `InboundSMSSensor` (polling fallback, metadata only)

Polls the Messages API and fires `plivo.inbound_sms` for each new inbound SMS.
Needs no public endpoint, but the Plivo message list/detail API does **not**
return the message text, so this path carries only metadata (`message_uuid`,
`from_number`, `to_number`, state, type, time) — it cannot read the SMS body.
Use it only when you cannot expose a webhook.

## Notes

* All numbers are in E.164 format, e.g. `+14151234567`.
* Sending an SMS and placing a call are **not idempotent** — every action bills
  and sends, so guard retries in your rules/workflows.
