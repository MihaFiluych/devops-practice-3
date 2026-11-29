CREATE TABLE IF NOT EXISTS items (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);

INSERT INTO items (name, description) VALUES
    ('Docker', 'Контейнеризация приложения'),
    ('PostgreSQL', 'Реляционная база данных'),
    ('GitHub Actions', 'Автоматизация CI/CD')
ON CONFLICT (name) DO NOTHING;
