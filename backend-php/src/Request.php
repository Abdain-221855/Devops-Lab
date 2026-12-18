<?php

declare(strict_types=1);

namespace App;

final class Request
{
    /**
     * @param array<string, string> $headers lower-cased header names
     * @param array<string, mixed> $query
     * @param array<string, mixed>|null $json
     * @param array<string, array{name: string, tmp_name: string, type: string}> $files
     */
    public function __construct(
        public readonly string $method,
        public readonly string $path,
        public readonly array $headers = [],
        public readonly array $query = [],
        public readonly ?array $json = null,
        public readonly array $files = [],
    ) {
    }

    public static function fromGlobals(): self
    {
        $path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
        $headers = [];
        foreach (getallheaders() as $name => $value) {
            $headers[strtolower($name)] = $value;
        }
        $json = null;
        $raw = file_get_contents('php://input');
        if ($raw !== false && $raw !== '' && str_contains($headers['content-type'] ?? '', 'json')) {
            $decoded = json_decode($raw, true);
            $json = is_array($decoded) ? $decoded : null;
        }
        $files = [];
        foreach ($_FILES as $key => $file) {
            if (is_array($file) && is_string($file['tmp_name'] ?? null) && ($file['error'] ?? 1) === UPLOAD_ERR_OK) {
                $files[$key] = ['name' => (string) $file['name'], 'tmp_name' => $file['tmp_name'], 'type' => (string) ($file['type'] ?? '')];
            }
        }

        return new self($_SERVER['REQUEST_METHOD'] ?? 'GET', rtrim($path, '/') ?: '/', $headers, $_GET, $json, $files);
    }

    public function header(string $name): ?string
    {
        return $this->headers[strtolower($name)] ?? null;
    }

    public function bearerToken(): ?string
    {
        $header = $this->header('authorization');
        if ($header !== null && preg_match('/^Bearer\s+(\S+)$/i', $header, $m) === 1) {
            return $m[1];
        }

        return null;
    }
}
