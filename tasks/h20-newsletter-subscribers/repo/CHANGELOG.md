# Changelog

## 2.1.0

- Gmail ignores dots in the local part, so "j.doe@gmail.com" and
  "jdoe@gmail.com" reach the same inbox. They are now treated as one
  subscriber (googlemail.com addresses too).

## 2.0.0

- Plus tags are ignored: "ann+news@example.org" is the same subscriber
  as "ann@example.org".

## 1.0.0

- Subscriber lists can be merged without duplicates (case-insensitive).
