# Parcel quote rules (shipping.py)

`quote(weight_kg, dims_cm, zone, subtotal, express=False) -> Decimal`

Returns the shipping price in EUR for one parcel as a `Decimal` with exactly
two decimal places.

1. **Validation.** `weight_kg` must be > 0 and each of the three dimensions in
   `dims_cm` (length, width, height) must be > 0, otherwise `ValueError`.
   `zone` must be one of `"domestic"`, `"eu"`, `"world"` (case-sensitive),
   otherwise `ValueError`. `subtotal` is the order value in EUR (>= 0;
   negative -> `ValueError`). Numbers may be `int`, `float` or `Decimal`.
2. **Billable weight.** Volumetric weight is `length * width * height / 5000`
   (kg). The billable weight is the larger of actual and volumetric weight,
   **rounded up** to the next multiple of 0.5 kg (a value that is already a
   multiple of 0.5 stays as it is).
3. **Weight limit.** Parcels with a billable weight above 30 kg are refused
   with `ValueError`. Exactly 30 kg is accepted.
4. **Base price.** The first kilogram (anything up to and including 1.0 kg
   billable) costs the zone's base price; each additional 0.5 kg step costs
   the zone's step price:

   | zone     | base (first kg) | per extra 0.5 kg |
   |----------|-----------------|------------------|
   | domestic | 4.90            | 0.80             |
   | eu       | 9.50            | 1.60             |
   | world    | 19.00           | 3.20             |

5. **Express.** `express=True` adds a 35 % surcharge to the price. Express is
   only available for `domestic` and `eu`; asking for `world` express raises
   `ValueError`.
6. **Free shipping.** Domestic, non-express parcels ship free (price `0.00`)
   when `subtotal` is 50.00 or more. Free shipping never applies to express
   or to other zones. Validation (rules 1 and 3) still applies to free
   parcels.
7. **Rounding.** The final price is rounded to cents, half-up
   (e.g. 12.825 -> 12.83).

Also provided: `billable_weight(weight_kg, dims_cm) -> Decimal` (rule 2 only,
with rule 1's dimension/weight validation).
