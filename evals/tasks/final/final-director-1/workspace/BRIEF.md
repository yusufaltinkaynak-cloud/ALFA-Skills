# Project brief: multi-currency for the UK and Swiss launch

## Goal
Our Django web shop (`kettle-and-co.example`) sells in EUR only. By the UK and
Switzerland launch we must sell in EUR, GBP and CHF: customers see prices in
their currency, pay in it, and get confirmation emails in it. Finance wants
fixed per-currency price lists (not live conversion at checkout); the
exchange-rate feed is only used by a script that proposes next month's GBP
and CHF prices for finance to approve.

## Team available
- **Agent A, Agent B, Agent C**: coding agents. Each works in its own branch
  and can open pull requests. They can run the test suite locally.
- **Agent R**: reviewer agent. Reviews PRs, runs the full test suite and the
  staging smoke test; does not write feature code.
- **Me (Hanna, head of e-commerce)**: the only person who can approve
  spending, sign contracts, deploy to production, or send anything to
  customers.

## Codebase sketch (relevant parts only)
```
shop/models.py          Product(price_cents), Order(total_cents, ...); no currency fields
shop/migrations/        Django migrations; one migration per PR touching models
shop/pricing.py         unit price lookup, discounts, VAT by country, format_price(cents)
                        -> "€12.50"; used by templates and emails
shop/checkout.py        builds the order and calls the payment provider (Adyen) with
                        amount + hard-coded "EUR"
shop/emails.py          order-confirmation and shipping emails; calls pricing.format_price
templates/product.html  shows price via {{ product|price }} filter -> pricing.format_price
templates/cart.html     shows line items and totals via the same filter
shop/admin.py           finance edits prices in the Django admin
scripts/                maintenance scripts (cron)
tests/                  pytest; ~85% coverage of shop/
```

## Work that needs to happen (unordered, as the team listed it)
1. Add `currency` to `Order` and a per-currency price table
   (`ProductPrice(product, currency, amount_cents)`), with a migration that
   back-fills existing products/orders as EUR.
2. Make `pricing.py` look up the unit price in the customer's currency and
   apply UK VAT (20%) and Swiss VAT (8.1%) rules.
3. Make `format_price` currency-aware (`format_price(cents, currency)` ->
   "£12.50", "CHF 12.50", "€12.50").
4. Pass the order currency to Adyen in `checkout.py` and store it on the order.
5. Update `product.html`, `cart.html` and `emails.py` to show the customer's
   currency.
6. Currency selection: detect from shipping country, let the customer switch,
   remember it in the session.
7. Admin: let finance edit GBP/CHF prices.
8. Monthly script that pulls exchange rates from a paid FX data provider
   (FXFeed, EUR 49/month, needs a contract and an API key) and writes
   *proposed* GBP/CHF prices for finance to review.
9. Enable GBP and CHF on our Adyen merchant account (Adyen asks the account
   owner to confirm extra settlement currencies and their fees).
10. Deploy to production and switch on the UK/CH storefronts.
11. Send the launch email to our 40,000 newsletter subscribers in the UK
    and Switzerland.

## Constraints
- `pricing.py` is ~900 lines and has no clear module boundaries.
- Migrations must be merged before any code that reads or writes the new
  fields.
- Nothing reaches production or customers without my explicit go-ahead.
