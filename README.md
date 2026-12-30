## Complete a word pattern

Send a pattern to `POST /complete`. Use letters and `*`, where each `*` stands for one letter. Patterns must be 2–20 characters and include at least one letter and one `*`.

Example request:

```json
{"pattern":"APP*E"}
```

The endpoint returns matching mock words. Invalid patterns return 422.
