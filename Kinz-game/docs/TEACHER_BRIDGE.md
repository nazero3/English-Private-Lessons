# Teacher platform bridge

Kinz Arcade stays a sibling service. `english-tutor-react` should call it with a service token after an optional post-lesson assign.

## Create mission

`POST {KINZ_GAME_URL}/internal/missions`

`KINZ_GAME_URL` is the arcade API itself (`http://127.0.0.1:8001` locally, the arcade API container on the docker network in production). The public site does not proxy `/internal`. Do not point this at `https://kinz-teach.cloud/arcade`.

Headers:

- `X-Service-Token: <shared secret>`
- `Content-Type: application/json`

Body:

```json
{
  "focus": "grammar",
  "theme": "From lesson.grammar / theme",
  "unit_label": "Unit 4",
  "student_display_name": "Student roster name",
  "session_id": "<lesson_sessions.id>",
  "student_id": "<students.id>",
  "lesson_id": "<lessons.id or null>",
  "curriculum": "optional catalog key",
  "items": [
    {
      "id": "q1",
      "type": "mcq",
      "prompt": "…",
      "options": ["a", "b", "c"],
      "correct": 1,
      "skill_tag": "present_simple"
    },
    {
      "id": "q2",
      "type": "fill",
      "prompt": "…",
      "answer": ["goes", "go"],
      "skill_tag": "present_simple"
    }
  ]
}
```

Response:

```json
{
  "mission_id": "uuid",
  "code": "AB12XYZ",
  "play_url_path": "/?code=AB12XYZ",
  "focus": "grammar",
  "expires_at": "…",
  "item_count": 8
}
```

Teacher UI shows `code` and `KINZ_GAME_PUBLIC_URL + play_url_path`.

## Suggested teacher-app hook

After successful `endSession` in `LessonPresencePanel.jsx`, optional panel:

1. Teacher picks focus (`grammar` | `vocab` | `reading`)
2. Teacher API resolves unit items (pack `quiz_bank` / EF exercises)
3. Teacher API proxies to Arcade `POST /internal/missions`
4. Persist `mission_id` + best score later on the session

## Player results (next)

Webhook or poll (not shipped yet): Arcade can POST best score + weak skills to teacher `TEACHER_WEBHOOK_URL` when a run finishes. Until then, teachers verify via student stamp / asking the score.

## Env on teacher API

```
KINZ_GAME_URL=http://127.0.0.1:8001
KINZ_GAME_SERVICE_TOKEN=<same value as the arcade SERVICE_TOKEN>
KINZ_GAME_PUBLIC_URL=http://127.0.0.1:5174
```
