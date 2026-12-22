# Which email should we send, and to whom?

**Send the men's email to everyone.** Both emails beat sending nothing, and the men's email did
better on every measure. Choosing an email per customer did not do better than that in our test.

## What we tested

64,000 customers of an online shop, all of whom had bought in the past year, were split at random
into three groups: men's email, women's email, or no email. We counted visits, purchases and
spending over the next two weeks. The split was healthy (p = 0.904).

## What happened

Extra results per customer emailed, compared with no email (95% intervals):

| | Men's email | Women's email |
|---|---|---|
| Visits | +7.66 points (7.00 to 8.32) | +4.52 points (3.89 to 5.16) |
| Purchases | +0.68 points (0.50 to 0.86) | +0.31 points (0.15 to 0.47) |
| Spending | +$0.77 ($0.49 to $1.05) | +$0.42 ($0.17 to $0.68) |

For every 1,000 customers emailed, that is about 7 extra purchases for the men's email and 3 for the
women's. Neither email reduced visits or spending, so no guardrail was broken.

## Who should get it?

Everyone, for now. We trained models to pick the best email, or none, for each customer, and tried
them on 19,201 customers they had not seen:

| Policy | Extra purchases per 1,000 customers |
|---|---|
| Men's email to everyone | 6.7 (3.6 to 10.1) |
| T-learner picks per customer | 4.7 (2.0 to 7.8) |
| X-learner picks per customer | 3.7 (1.2 to 6.8) |

The X-learner's shortfall is larger than chance would explain (-5.6 to -0.6 per 1,000). The
T-learner's could be chance (-4.5 to +0.3).

If the budget cannot cover everyone, we have no evidence that either ranking beats choosing customers
at random. Only 174 of the unseen customers bought anything, which is too few to tell.

## Does it pay?

That depends on two numbers this data does not contain: the cost of each contact and the profit on
each sale. At an assumed ₹10 per contact, emailing everyone breaks even when an extra sale earns
about ₹1,490, and that figure could be anywhere from about ₹990 to ₹2,780. Cheaper contacts lower
the bar in proportion.

So profit is likely but not certain. If an extra sale earned ₹2,500, emailing the 12,784 customers
in our test comparison would make about ₹87,000, with a range from a ₹13,000 loss to a ₹197,000
profit.

## What to keep in mind

- **Two weeks only.** We cannot see whether customers bought later, or simply bought sooner.
- **Old and American.** The data is from a US shop in 2008. Test again before relying on it today.
- **A few buyers drive spending.** About 99% of customers spent nothing, so the spending figures are
  less certain than the visit figures.
- **No unsubscribe data.** A real decision needs it, especially when emailing everyone.

## Next step

Run a new test of the men's email against no email, and record unsubscribes and contact costs. To
detect a rise as large as the one seen here (0.68 points), it needs about 3,100 customers per group.
To allow for a smaller effect, use more.

Every number comes from [RESULTS.md](../RESULTS.md), except the break-even figures. Those are ₹10
divided by the extra purchases per customer on the unseen customers: 0.0067 (0.0036 to 0.0101).
