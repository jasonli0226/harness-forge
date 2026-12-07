# Changelog

## 2.1.0

- `normalize` accepts numbers typed with punctuation, such as `(555) 123-4567`,
  `555.123.4567` or `555-123-4567`. Before, only spaces were tolerated and
  everything else was rejected as invalid, which was the top complaint from the
  sign-up form.

## 2.0.0

- Numbers are stored in E.164 form (`+15551234567`).
- Added `same_number` and `format_display`.
