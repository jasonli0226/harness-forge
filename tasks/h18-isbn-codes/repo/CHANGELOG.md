# Changelog

## 1.2.0

- Codes may now carry an ISBN label, as printed on book covers:
  "ISBN 978-0-306-40615-7", "ISBN-10: 0-306-40615-2" or
  "ISBN-13: 978-0-306-40615-7". `normalize` removes the label before the
  code is validated.

## 1.1.0

- Added `to_isbn13` to convert an ISBN-10 to its ISBN-13 form.
- ISBNs may be written with hyphens or spaces, e.g. "978-0-306-40615-7".

## 1.0.0

- ISBN-10 and ISBN-13 validation.
