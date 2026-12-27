-- One row per support ticket. audit_label exists only for the ~15% a human audited.
select
    ticket_id,
    customer_id,
    cast(created_at as timestamp)                        as created_at,
    message,
    audit_label,
    audit_label is not null                              as is_audited
from {{ ref('raw_support_tickets') }}
