<?php

declare(strict_types=1);

namespace App;

use PDO;

/** Minimal REST router: auth/session workflow, catalog, prediction orchestration, submissions. */
final class App
{
    private const TOKEN_TTL = 86400;

    /** @param list<string> $allowedOrigins */
    public function __construct(
        private readonly PDO $db,
        private readonly MlClient $ml,
        private readonly array $allowedOrigins = [],
    ) {
    }

    public function handle(Request $request): Response
    {
        if ($request->method === 'OPTIONS') {
            $response = new Response(204);
        } else {
            try {
                $response = $this->route($request);
            } catch (\Throwable $e) {
                error_log($e->getMessage());
                $response = Response::error('Internal server error', 500);
            }
        }

        return $this->withCors($request, $response);
    }

    private function withCors(Request $request, Response $response): Response
    {
        $origin = $request->header('origin');
        if ($origin !== null && (in_array('*', $this->allowedOrigins, true) || in_array($origin, $this->allowedOrigins, true))) {
            $response->headers['Access-Control-Allow-Origin'] = $origin;
            $response->headers['Vary'] = 'Origin';
            $response->headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization';
            $response->headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS';
            $response->headers['Access-Control-Max-Age'] = '600';
        }

        return $response;
    }

    private function route(Request $r): Response
    {
        $m = $r->method;
        $p = $r->path;

        if ($m === 'GET' && $p === '/api/health') {
            $ml = $this->ml->isHealthy();

            return Response::json(['status' => $ml ? 'ok' : 'degraded', 'php' => PHP_VERSION, 'ml_service' => $ml ? 'up' : 'down', 'engine' => $this->ml instanceof HttpMlClient ? 'python-http' : 'php-native'], 200);
        }
        if ($m === 'POST' && $p === '/api/auth/register') {
            return $this->register($r);
        }
        if ($m === 'POST' && $p === '/api/auth/login') {
            return $this->login($r);
        }
        if ($m === 'GET' && $p === '/api/auth/me') {
            $user = $this->authenticate($r);

            return $user === null ? Response::error('Authentication required', 401) : Response::json(['user' => $user]);
        }
        if ($m === 'POST' && $p === '/api/auth/logout') {
            $token = $r->bearerToken();
            if ($token !== null) {
                $this->db->prepare('DELETE FROM sessions WHERE token_hash = ?')->execute([hash('sha256', $token)]);
            }

            return Response::json(['status' => 'logged_out']);
        }
        if ($m === 'GET' && $p === '/api/catalog') {
            return $this->catalogList($r);
        }
        if ($m === 'GET' && preg_match('#^/api/catalog/(\d+)$#', $p, $match) === 1) {
            return $this->catalogDetail((int) $match[1]);
        }
        if ($m === 'POST' && $p === '/api/catalog') {
            $user = $this->authenticate($r);

            return $user === null ? Response::error('Authentication required', 401) : $this->catalogCreate($r, $user);
        }
        if (in_array($m, ['PUT', 'DELETE'], true) && preg_match('#^/api/catalog/(\d+)$#', $p, $match) === 1) {
            $user = $this->authenticate($r);
            if ($user === null) {
                return Response::error('Authentication required', 401);
            }

            return $m === 'PUT' ? $this->catalogUpdate($r, $user, (int) $match[1]) : $this->catalogDelete($user, (int) $match[1]);
        }
        if ($m === 'POST' && $p === '/api/predict') {
            $features = $r->json;
            if ($features === null) {
                return Response::error('JSON body must be an object', 400);
            }
            $result = $this->ml->predict($features);

            return Response::json($result['body'], $result['status']);
        }
        if ($m === 'POST' && $p === '/api/predict-upload') {
            $file = $r->files['file'] ?? null;
            if ($file === null) {
                return Response::error('Upload a CSV file in the file field', 400);
            }
            $result = $this->ml->predictUpload($file['tmp_name'], $file['name']);

            return Response::json($result['body'], $result['status']);
        }
        if ($p === '/api/submissions' && in_array($m, ['GET', 'POST'], true)) {
            $user = $this->authenticate($r);
            if ($user === null) {
                return Response::error('Authentication required', 401);
            }

            return $m === 'POST' ? $this->submit($r, $user) : $this->submissionList($user);
        }
        if ($m === 'GET' && preg_match('#^/api/submissions/(\d+)$#', $p, $match) === 1) {
            $user = $this->authenticate($r);
            if ($user === null) {
                return Response::error('Authentication required', 401);
            }

            return $this->submissionDetail($user, (int) $match[1]);
        }

        return Response::error('Not found', 404);
    }

    private function register(Request $r): Response
    {
        $body = $r->json ?? [];
        $name = trim((string) ($body['name'] ?? ''));
        $email = strtolower(trim((string) ($body['email'] ?? '')));
        $password = (string) ($body['password'] ?? '');
        if ($name === '' || mb_strlen($name) > 80) {
            return Response::error('Name is required (max 80 characters)', 422);
        }
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
            return Response::error('A valid email is required', 422);
        }
        if (strlen($password) < 8) {
            return Response::error('Password must be at least 8 characters', 422);
        }
        $exists = $this->db->prepare('SELECT 1 FROM users WHERE email = ?');
        $exists->execute([$email]);
        if ($exists->fetchColumn() !== false) {
            return Response::error('Email is already registered', 409);
        }
        $this->db->prepare('INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)')
            ->execute([$name, $email, password_hash($password, PASSWORD_DEFAULT), gmdate('c')]);
        $id = (int) $this->db->lastInsertId();

        return Response::json(['user' => ['id' => $id, 'name' => $name, 'email' => $email]], 201);
    }

    private function login(Request $r): Response
    {
        $body = $r->json ?? [];
        $email = strtolower(trim((string) ($body['email'] ?? '')));
        $stmt = $this->db->prepare('SELECT * FROM users WHERE email = ?');
        $stmt->execute([$email]);
        $row = $stmt->fetch();
        if (!is_array($row) || !password_verify((string) ($body['password'] ?? ''), (string) $row['password_hash'])) {
            return Response::error('Invalid email or password', 401);
        }
        $token = bin2hex(random_bytes(32));
        $this->db->prepare('INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)')
            ->execute([hash('sha256', $token), $row['id'], time() + self::TOKEN_TTL]);

        return Response::json([
            'token' => $token,
            'expires_in' => self::TOKEN_TTL,
            'user' => ['id' => (int) $row['id'], 'name' => $row['name'], 'email' => $row['email']],
        ]);
    }

    /** @return array{id: int, name: string, email: string}|null */
    private function authenticate(Request $r): ?array
    {
        $token = $r->bearerToken();
        if ($token === null) {
            return null;
        }
        $stmt = $this->db->prepare('SELECT u.id, u.name, u.email FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ? AND s.expires_at > ?');
        $stmt->execute([hash('sha256', $token), time()]);
        $row = $stmt->fetch();

        return is_array($row) ? ['id' => (int) $row['id'], 'name' => (string) $row['name'], 'email' => (string) $row['email']] : null;
    }

    private function catalogList(Request $r): Response
    {
        $page = max(1, (int) ($r->query['page'] ?? 1));
        $perPage = min(50, max(1, (int) ($r->query['per_page'] ?? 10)));
        $where = [];
        $args = [];
        foreach (['class' => 'travel_class', 'type' => 'travel_type', 'label' => 'actual_label'] as $param => $column) {
            if (isset($r->query[$param]) && is_string($r->query[$param]) && $r->query[$param] !== '') {
                $where[] = "$column = ?";
                $args[] = $r->query[$param];
            }
        }
        $clause = $where === [] ? '' : ' WHERE ' . implode(' AND ', $where);
        $count = $this->db->prepare('SELECT COUNT(*) FROM catalog' . $clause);
        $count->execute($args);
        $total = (int) $count->fetchColumn();
        $stmt = $this->db->prepare('SELECT id, features, travel_class, travel_type, actual_label FROM catalog' . $clause . ' ORDER BY id LIMIT ? OFFSET ?');
        $stmt->execute([...$args, $perPage, ($page - 1) * $perPage]);
        $items = array_map(fn (array $row): array => $this->catalogRow($row, false), $stmt->fetchAll());

        return Response::json(['page' => $page, 'per_page' => $perPage, 'total' => $total, 'items' => $items]);
    }

    private function catalogDetail(int $id, int $status = 200): Response
    {
        $stmt = $this->db->prepare('SELECT id, features, travel_class, travel_type, actual_label FROM catalog WHERE id = ?');
        $stmt->execute([$id]);
        $row = $stmt->fetch();

        return is_array($row) ? Response::json($this->catalogRow($row, true), $status) : Response::error('Record not found', 404);
    }

    private const LABELS = ['satisfied', 'neutral or dissatisfied'];

    /** @param array{id: int, name: string, email: string} $user */
    private function catalogCreate(Request $r, array $user): Response
    {
        $body = $r->json ?? [];
        $features = $body['features'] ?? null;
        $label = (string) ($body['actual_label'] ?? 'neutral or dissatisfied');
        if (!is_array($features)) {
            return Response::error('features object is required', 400);
        }
        if (!in_array($label, self::LABELS, true)) {
            return Response::error('actual_label must be "satisfied" or "neutral or dissatisfied"', 422);
        }
        // The research model service is the single source of truth for feature validation.
        $check = $this->ml->predict($features);
        if ($check['status'] !== 200) {
            return Response::json($check['body'], $check['status']);
        }
        $this->db->prepare('INSERT INTO catalog (features, travel_class, travel_type, actual_label, owner_id) VALUES (?, ?, ?, ?, ?)')
            ->execute([json_encode($features), (string) ($features['Class'] ?? ''), (string) ($features['Type of Travel'] ?? ''), $label, $user['id']]);

        return $this->catalogDetail((int) $this->db->lastInsertId(), 201);
    }

    /** @param array{id: int, name: string, email: string} $user */
    private function catalogUpdate(Request $r, array $user, int $id): Response
    {
        $owned = $this->ownedRecord($user, $id);
        if ($owned instanceof Response) {
            return $owned;
        }
        $label = (string) ($r->json['actual_label'] ?? '');
        if (!in_array($label, self::LABELS, true)) {
            return Response::error('actual_label must be "satisfied" or "neutral or dissatisfied"', 422);
        }
        $this->db->prepare('UPDATE catalog SET actual_label = ? WHERE id = ?')->execute([$label, $id]);

        return $this->catalogDetail($id);
    }

    /** @param array{id: int, name: string, email: string} $user */
    private function catalogDelete(array $user, int $id): Response
    {
        $owned = $this->ownedRecord($user, $id);
        if ($owned instanceof Response) {
            return $owned;
        }
        $this->db->prepare('DELETE FROM catalog WHERE id = ?')->execute([$id]);

        return Response::json(['status' => 'deleted', 'id' => $id]);
    }

    /**
     * Seeded records have no owner and are read-only; user-created records can only be changed by their owner.
     *
     * @param array{id: int, name: string, email: string} $user
     */
    private function ownedRecord(array $user, int $id): ?Response
    {
        $stmt = $this->db->prepare('SELECT owner_id FROM catalog WHERE id = ?');
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return Response::error('Record not found', 404);
        }
        if ($row['owner_id'] === null || (int) $row['owner_id'] !== $user['id']) {
            return Response::error('You can only modify records you created', 403);
        }

        return null;
    }

    /**
     * @param array<string, mixed> $row
     * @return array<string, mixed>
     */
    private function catalogRow(array $row, bool $withFeatures): array
    {
        $item = [
            'id' => (int) $row['id'],
            'class' => $row['travel_class'],
            'type_of_travel' => $row['travel_type'],
            'actual_label' => $row['actual_label'],
        ];
        if ($withFeatures) {
            $item['features'] = json_decode((string) $row['features'], true);
        }

        return $item;
    }

    /** @param array{id: int, name: string, email: string} $user */
    private function submit(Request $r, array $user): Response
    {
        $body = $r->json ?? [];
        $features = $body['features'] ?? null;
        $catalogId = isset($body['catalog_id']) ? (int) $body['catalog_id'] : null;
        if ($features === null && $catalogId !== null) {
            $stmt = $this->db->prepare('SELECT features FROM catalog WHERE id = ?');
            $stmt->execute([$catalogId]);
            $found = $stmt->fetchColumn();
            if ($found === false) {
                return Response::error('Record not found', 404);
            }
            $features = json_decode((string) $found, true);
        }
        if (!is_array($features)) {
            return Response::error('Provide features or a catalog_id', 400);
        }
        $result = $this->ml->predict($features);
        if ($result['status'] !== 200) {
            return Response::json($result['body'], $result['status']);
        }
        $this->db->prepare('INSERT INTO submissions (user_id, catalog_id, features, prediction, probability, created_at) VALUES (?, ?, ?, ?, ?, ?)')
            ->execute([$user['id'], $catalogId, json_encode($features), $result['body']['prediction'] ?? '', $result['body']['probability_satisfied'] ?? 0, gmdate('c')]);
        $id = (int) $this->db->lastInsertId();

        return Response::json([
            'id' => $id,
            'status' => 'recorded',
            'prediction' => $result['body']['prediction'] ?? null,
            'probability_satisfied' => $result['body']['probability_satisfied'] ?? null,
            'explanation' => $result['body']['explanation'] ?? [],
        ], 201);
    }

    /**
     * @param array{id: int, name: string, email: string} $user
     */
    private function submissionList(array $user): Response
    {
        $stmt = $this->db->prepare('SELECT id, catalog_id, prediction, probability, created_at FROM submissions WHERE user_id = ? ORDER BY id DESC LIMIT 100');
        $stmt->execute([$user['id']]);

        return Response::json(['items' => $stmt->fetchAll()]);
    }

    /**
     * @param array{id: int, name: string, email: string} $user
     */
    private function submissionDetail(array $user, int $id): Response
    {
        $stmt = $this->db->prepare('SELECT * FROM submissions WHERE id = ? AND user_id = ?');
        $stmt->execute([$id, $user['id']]);
        $row = $stmt->fetch();
        if (!is_array($row)) {
            return Response::error('Submission not found', 404);
        }
        $row['features'] = json_decode((string) $row['features'], true);

        return Response::json($row);
    }
}
