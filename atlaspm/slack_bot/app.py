from __future__ import annotations

from flask import Flask, jsonify, request

from atlaspm.app import build_orchestrator
from atlaspm.errors import ConfirmRequiredError

app = Flask(__name__)
orch = build_orchestrator()


@app.post("/slack/commands")
def slack_commands():
    command = request.form.get("command", "")
    text = (request.form.get("text", "") or "").strip()
    actor = request.form.get("user_name", "slack-user")

    try:
        if command == "/pulse":
            project_key = text.split()[0] if text else "PROJ"
            report = orch.pulse(project_key, actor=actor)
        elif command == "/triage":
            parts = text.split()
            project_key = parts[0] if parts else "PROJ"
            confirm = "--confirm" in parts
            post_nudges = "--post-nudges" in parts
            report = orch.triage(project_key, actor=actor, confirm=confirm, post_nudges=post_nudges)
        elif command == "/release-check":
            parts = text.split()
            if len(parts) < 2:
                return jsonify({"response_type": "ephemeral", "text": "Usage: /release-check <service> <env>"}), 200
            report = orch.release_check(parts[0], parts[1], actor=actor)
        else:
            return jsonify({"response_type": "ephemeral", "text": f"Unsupported command: {command}"}), 200
    except ConfirmRequiredError as exc:
        return jsonify({"response_type": "ephemeral", "text": f"error: {exc}"}), 200
    except Exception as exc:  # noqa: BLE001
        return jsonify({"response_type": "ephemeral", "text": f"atlaspm failed: {exc}"}), 200

    return jsonify({"response_type": "ephemeral", "text": report.to_markdown()}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3000)
