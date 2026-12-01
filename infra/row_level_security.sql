-- Tenant isolation enforced in the database, not just in the API.
-- The API sets app.firm_id from the authenticated token on every transaction.

ALTER TABLE firms ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE gstins ENABLE ROW LEVEL SECURITY;
ALTER TABLE periods ENABLE ROW LEVEL SECURITY;
ALTER TABLE uploads ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE match_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE match_pairs ENABLE ROW LEVEL SECURITY;
ALTER TABLE mismatch_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE item_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE claims ENABLE ROW LEVEL SECURITY;

-- Every tenant table carries firm_id; the policy restricts rows to the session firm.
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['users','clients','gstins','periods','uploads','invoices',
                           'match_runs','match_pairs','mismatch_items','item_events','claims']
  LOOP
    EXECUTE format(
      'CREATE POLICY tenant_isolation ON %I USING (firm_id = current_setting(''app.firm_id'', true))', t);
  END LOOP;
END $$;

-- Audit log: no policy grants UPDATE or DELETE, and the API exposes no such route.
REVOKE UPDATE, DELETE ON item_events FROM PUBLIC;
