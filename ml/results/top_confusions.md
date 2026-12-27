| true intent | predicted | count |
|---|---|---|
| why_verify_identity | verify_my_identity | 7 |
| card_payment_not_recognised | compromised_card | 5 |
| declined_transfer | declined_card_payment | 5 |
| get_disposable_virtual_card | getting_virtual_card | 5 |
| fiat_currency_support | exchange_via_app | 4 |
| virtual_card_not_working | getting_virtual_card | 4 |
| balance_not_updated_after_bank_transfer | transfer_timing | 4 |
| card_arrival | card_delivery_estimate | 3 |

Example mistakes:

- "When will I get my card?" (true: card_arrival, predicted: card_delivery_estimate)
- "How long does a card delivery take?" (true: card_arrival, predicted: card_delivery_estimate)
- "How do I know when my card will arrive?" (true: card_arrival, predicted: card_delivery_estimate)
- "The app doesn't show the card I received." (true: card_linking, predicted: card_arrival)
- "Is it a good time to exchange?" (true: exchange_rate, predicted: exchange_via_app)
