# WaterWatch — MongoDB Database Schema

Database: `waterwatch`

## Collection: `users`

| Field         | Type     | Notes                                  |
|---------------|----------|------------------------------------------|
| `_id`         | ObjectId | Auto-generated                           |
| `user_id`     | String   | UUID, unique, used across the app        |
| `username`    | String   | Unique                                   |
| `email`       | String   | Unique                                   |
| `password`    | String   | Hashed (PBKDF2 via Django's hasher)      |
| `date_joined` | DateTime | UTC                                       |

```json
{
  "_id": "ObjectId('...')",
  "user_id": "9f1a1c3e-3b2e-4a9a-9c7e-2f6a2b8e0a11",
  "username": "demo_user",
  "email": "demo_user@example.com",
  "password": "pbkdf2_sha256$...",
  "date_joined": "2026-06-01T09:00:00Z"
}
```

## Collection: `daily_water_logs`

| Field         | Type     | Notes                                                    |
|---------------|----------|------------------------------------------------------------|
| `_id`         | ObjectId | Auto-generated                                             |
| `user_id`     | String   | References `users.user_id`                                 |
| `activity`    | String   | One of: Bathing, Drinking, Washing, Cooking, Gardening, Cleaning, Other |
| `litres_used` | Float    | Must be > 0 (validated by regex + exception handling)      |
| `date`        | Date     | Stored as `YYYY-MM-DD`                                      |
| `created_at`  | DateTime | UTC timestamp of entry creation                             |

```json
{
  "_id": "ObjectId('...')",
  "user_id": "9f1a1c3e-3b2e-4a9a-9c7e-2f6a2b8e0a11",
  "activity": "Bathing",
  "litres_used": 65.0,
  "date": "2026-07-18",
  "created_at": "2026-07-18T07:12:00Z"
}
```

### Indexes
```js
db.users.createIndex({ user_id: 1 }, { unique: true })
db.users.createIndex({ username: 1 }, { unique: true })
db.daily_water_logs.createIndex({ user_id: 1, date: 1 })
```

---

## Aggregation Pipelines

### 1. Monthly total usage
```js
db.daily_water_logs.aggregate([
  { $match: {
      user_id: "<user_id>",
      date: { $gte: "2026-07-01", $lte: "2026-07-31" }
  }},
  { $group: {
      _id: null,
      total_litres: { $sum: "$litres_used" }
  }}
])
```

### 2. Average daily usage (per month)
```js
db.daily_water_logs.aggregate([
  { $match: {
      user_id: "<user_id>",
      date: { $gte: "2026-07-01", $lte: "2026-07-31" }
  }},
  { $group: {
      _id: "$date",
      day_total: { $sum: "$litres_used" }
  }},
  { $group: {
      _id: null,
      avg_daily_usage: { $avg: "$day_total" }
  }}
])
```

### 3. Highest consumption activity (per month)
```js
db.daily_water_logs.aggregate([
  { $match: {
      user_id: "<user_id>",
      date: { $gte: "2026-07-01", $lte: "2026-07-31" }
  }},
  { $group: {
      _id: "$activity",
      total: { $sum: "$litres_used" }
  }},
  { $sort: { total: -1 } },
  { $limit: 1 }
])
```

These three pipelines are implemented in `backend/api/logic.py` inside
`ConservationAdvisor` / the monthly-report helpers, using PyMongo.
