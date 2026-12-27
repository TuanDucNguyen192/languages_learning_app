-- ============================================================
--  Language Tutor — schema Supabase (Postgres)
--  Chay: Supabase Dashboard -> SQL Editor -> New query -> paste -> Run
--  (hoac: supabase db push voi file nay)
-- ============================================================

create extension if not exists "pgcrypto";

-- ============================ TOPICS ============================
create table if not exists topics (
  id           bigint generated always as identity primary key,
  slug         text not null unique,
  name_vi      text not null,
  name_en      text not null,
  description  text,
  icon         text default '📘',
  color        text default '#3b82f6',
  order_index  integer not null default 0,
  lang         text not null default 'en',
  created_at   timestamptz not null default now()
);
create index if not exists idx_topics_lang on topics(lang);

-- ============================ DECKS =============================
create table if not exists decks (
  id           bigint generated always as identity primary key,
  topic_id     bigint not null references topics(id) on delete cascade,
  title        text not null,
  level        text not null default 'A2',
  part_no      integer not null default 1,
  description  text,
  order_index  integer not null default 0,
  created_at   timestamptz not null default now()
);
create index if not exists idx_decks_topic on decks(topic_id);

-- ============================ WORDS =============================
create table if not exists words (
  id           bigint generated always as identity primary key,
  deck_id      bigint not null references decks(id) on delete cascade,
  term         text not null,
  phonetic     text,
  pinyin       text,
  hanzi        text,
  pos          text,
  meaning_vi   text,
  meaning_en   text,
  example_en   text,
  example_vi   text,
  collocation  text,
  level        text default 'A2',
  notes        text,
  lang         text not null default 'en',
  created_at   timestamptz not null default now()
);
create index if not exists idx_words_deck on words(deck_id);
create index if not exists idx_words_lang on words(lang);
create index if not exists idx_words_term on words(term);

-- ========================== SRS CARDS ===========================
create table if not exists srs_cards (
  id           bigint generated always as identity primary key,
  word_id      bigint not null references words(id) on delete cascade,
  direction    text not null default 'en_vi',
  ease         double precision not null default 2.5,
  interval     integer not null default 0,
  repetitions  integer not null default 0,
  lapses       integer not null default 0,
  due_at       timestamptz not null default now(),
  last_review  timestamptz,
  state        text not null default 'new',
  unique (word_id, direction)
);
create index if not exists idx_srs_due on srs_cards(due_at);

-- ======================== REVIEW LOGS ===========================
create table if not exists review_logs (
  id           bigint generated always as identity primary key,
  word_id      bigint not null references words(id) on delete cascade,
  card_id      bigint references srs_cards(id) on delete cascade,
  direction    text,
  grade        integer not null,
  mode         text,
  created_at   timestamptz not null default now()
);
create index if not exists idx_logs_created on review_logs(created_at);

-- =========================== LESSONS ============================
create table if not exists lessons (
  id           bigint generated always as identity primary key,
  deck_id      bigint references decks(id) on delete cascade,
  topic_id     bigint,
  kind         text not null,
  title        text,
  payload      jsonb not null,
  lang         text not null default 'en',
  created_at   timestamptz not null default now()
);
create index if not exists idx_lessons_lang on lessons(lang);

-- ========================= WRITING TASKS ========================
create table if not exists writing_tasks (
  id            bigint generated always as identity primary key,
  lang          text not null default 'en',
  deck_id       bigint references decks(id) on delete set null,
  kind          text not null,
  exam          text,
  task_no       integer default 1,
  title         text,
  prompt_vi     text,
  prompt_text   text,
  requirements  jsonb,
  target_words  jsonb,
  min_words     integer,
  max_words     integer,
  time_limit    integer,
  sample        text,
  sample_vi     text,
  difficulty    text default 'B1',
  created_at    timestamptz not null default now()
);
create index if not exists idx_wtasks_lang on writing_tasks(lang);

-- ====================== WRITING SUBMISSIONS =====================
create table if not exists writing_submissions (
  id            bigint generated always as identity primary key,
  task_id       bigint references writing_tasks(id) on delete cascade,
  lang          text not null default 'en',
  content       text not null,
  word_count    integer,
  score         double precision,
  band          text,
  criteria      jsonb,
  errors        jsonb,
  strengths     jsonb,
  improvements  jsonb,
  corrected     text,
  model_answer  text,
  created_at    timestamptz not null default now()
);
create index if not exists idx_wsub_lang on writing_submissions(lang);

-- ========================= DICTATION LOGS =======================
create table if not exists dictation_logs (
  id           bigint generated always as identity primary key,
  word_id      bigint not null references words(id) on delete cascade,
  mode         text not null default 'word',
  typed        text,
  correct      integer not null default 0,
  score        integer not null default 0,
  created_at   timestamptz not null default now()
);
create index if not exists idx_dict_word on dictation_logs(word_id);

-- ========================= AUDIO LESSONS ========================
-- File am thanh luu bang Supabase Storage (bucket: audio), bang nay chi luu meta.
create table if not exists audio_lessons (
  id           bigint generated always as identity primary key,
  lang         text not null default 'en',
  title        text not null,
  filename     text,
  stored       text,          -- ten object trong bucket "audio"
  mime         text,
  size         bigint,
  duration     double precision,
  transcript   jsonb not null default '[]',
  created_at   timestamptz not null default now()
);
create index if not exists idx_audio_lang on audio_lessons(lang);

-- ========================== EXAM PAPERS =========================
create table if not exists exam_papers (
  id           bigint generated always as identity primary key,
  lang         text not null default 'en',
  title        text not null,
  level        text default 'B1',
  mode         text default 'mini',
  payload      jsonb not null,
  created_at   timestamptz not null default now()
);

-- ========================= EXAM ATTEMPTS ========================
create table if not exists exam_attempts (
  id            bigint generated always as identity primary key,
  paper_id      bigint not null references exam_papers(id) on delete cascade,
  answers       jsonb,
  listening_raw integer,
  listening_max integer,
  reading_raw   integer,
  reading_max   integer,
  writing_json  jsonb,
  created_at    timestamptz not null default now()
);
create index if not exists idx_attempt_paper on exam_attempts(paper_id);

-- =========================== SETTINGS ===========================
create table if not exists settings (
  key    text primary key,
  value  text
);

-- ============================================================
--  QUYEN TRUY CAP
--  Supabase binh thuong tu cap quyen cho anon/authenticated khi tao bang,
--  nhung mot so project thieu co che nay -> grant thu cong cho chac.
--  App ca nhan dung publishable/anon key nen can quyen day du (doc + CRUD).
-- ============================================================
GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL ON TABLES TO anon, authenticated;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL ON SEQUENCES TO anon, authenticated;

-- Tắt RLS cho toàn bộ bảng public (app cá nhân — nếu không, mọi thao tác ghi bị chặn)
DO $$
DECLARE r RECORD;
BEGIN
  FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public')
  LOOP
    EXECUTE format('ALTER TABLE public.%I DISABLE ROW LEVEL SECURITY', r.tablename);
  END LOOP;
END $$;

-- ============================================================
--  Storage bucket cho file audio (bo comment de tao tu dong):
--  insert into storage.buckets (id, name, public)
--  values ('audio', 'audio', true)
--  on conflict (id) do nothing;
-- ============================================================
