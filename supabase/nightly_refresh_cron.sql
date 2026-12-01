-- Nightly data refresh, triggered from Supabase instead of GitHub Actions.
--
-- Run once in the Supabase SQL editor (Dashboard -> SQL Editor). It stores
-- the app URL and admin token in Supabase Vault (encrypted at rest, never
-- in the cron job text), then schedules a daily POST to /api/refresh.
--
-- The endpoint returns within a second (the refresh runs in the
-- background on Render), so pg_net's timeout is not an issue. If the app's
-- in-app scheduler already ran today, the call is a harmless "skipped".

-- 1. Extensions (also toggleable under Database -> Extensions).
create extension if not exists pg_cron;
create extension if not exists pg_net;

-- 2. Secrets. Replace both placeholder values before running.
--    To change them later: select vault.update_secret(id, 'new value')
--    using the id from vault.secrets.
select vault.create_secret('https://YOUR-APP.onrender.com', 'soccer_ratings_base_url');
select vault.create_secret('YOUR_ADMIN_TOKEN', 'soccer_ratings_admin_token');

-- 3. Schedule: 03:00 UTC daily. Re-running cron.schedule with the same
--    job name updates the existing job instead of adding a second one.
select cron.schedule(
  'soccer-ratings-nightly-refresh',
  '0 3 * * *',
  $$
  select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets
             where name = 'soccer_ratings_base_url') || '/api/refresh',
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'X-Admin-Token', (select decrypted_secret from vault.decrypted_secrets
                         where name = 'soccer_ratings_admin_token')
    ),
    body := '{}'::jsonb,
    timeout_milliseconds := 30000
  );
  $$
);

-- Checking on it:
--   select * from cron.job;                                   -- the schedule
--   select * from cron.job_run_details order by start_time desc limit 5;
--   select id, status_code, content from net._http_response order by created desc limit 5;
--   select * from scheduled_runs;                             -- what the app recorded
--
-- Removing it:
--   select cron.unschedule('soccer-ratings-nightly-refresh');
