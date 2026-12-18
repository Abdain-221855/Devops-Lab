<?php

declare(strict_types=1);

namespace App;

use PDO;

final class Database
{
    public static function connect(string $dsn): PDO
    {
        $pdo = new PDO($dsn);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $pdo->setAttribute(PDO::ATTR_DEFAULT_FETCH_MODE, PDO::FETCH_ASSOC);
        $pdo->exec('PRAGMA foreign_keys = ON');
        self::migrate($pdo);

        return $pdo;
    }

    private static function migrate(PDO $pdo): void
    {
        $pdo->exec('CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at INTEGER NOT NULL
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS catalog (
            id INTEGER PRIMARY KEY,
            features TEXT NOT NULL,
            travel_class TEXT NOT NULL,
            travel_type TEXT NOT NULL,
            actual_label TEXT NOT NULL,
            owner_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL
        )');
        $columns = array_column($pdo->query('PRAGMA table_info(catalog)')->fetchAll(), 'name');
        if (!in_array('owner_id', $columns, true)) {
            $pdo->exec('ALTER TABLE catalog ADD COLUMN owner_id INTEGER NULL');
        }
        $pdo->exec('CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            catalog_id INTEGER NULL,
            features TEXT NOT NULL,
            prediction TEXT NOT NULL,
            probability REAL NOT NULL,
            created_at TEXT NOT NULL
        )');
    }

    /** Load the sampled passenger-record catalog from the dataset subset once. */
    public static function seedCatalog(PDO $pdo, string $seedFile): int
    {
        $count = (int) $pdo->query('SELECT COUNT(*) FROM catalog')->fetchColumn();
        if ($count > 0 || !is_file($seedFile)) {
            return $count;
        }
        $rows = json_decode((string) file_get_contents($seedFile), true);
        if (!is_array($rows)) {
            return 0;
        }
        $insert = $pdo->prepare('INSERT INTO catalog (id, features, travel_class, travel_type, actual_label) VALUES (?, ?, ?, ?, ?)');
        $pdo->beginTransaction();
        foreach ($rows as $row) {
            $features = $row['features'];
            $insert->execute([$row['id'], json_encode($features), $features['Class'], $features['Type of Travel'], $row['satisfaction']]);
        }
        $pdo->commit();

        return count($rows);
    }
}
