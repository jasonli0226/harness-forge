# Changelog

## 1.2.0

- ISBNs may now be written with hyphens or spaces, e.g. "978-0-306-40615-7"
  or "0 306 40615 2". `normalize` now strips the separators before the
  code is validated.

## 1.1.0

- Added `to_isbn13` to convert an ISBN-10 to its ISBN-13 form.

## 1.0.0

- ISBN-10 and ISBN-13 validation.
