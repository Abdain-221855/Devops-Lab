<?php

declare(strict_types=1);

namespace App;

/** Calls the internal Flask research-model microservice over the Docker network. */
final class HttpMlClient implements MlClient
{
    public function __construct(private readonly string $baseUrl, private readonly int $timeout = 15)
    {
    }

    public function predict(array $features): array
    {
        return $this->request('POST', '/api/predict', [
            CURLOPT_POSTFIELDS => json_encode($features, JSON_THROW_ON_ERROR),
            CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
        ]);
    }

    public function predictUpload(string $path, string $filename): array
    {
        return $this->request('POST', '/api/predict-upload', [
            CURLOPT_POSTFIELDS => ['file' => new \CURLFile($path, 'text/csv', $filename)],
        ]);
    }

    public function isHealthy(): bool
    {
        $result = $this->request('GET', '/api/health');

        return $result['status'] === 200;
    }

    /**
     * @param array<int, mixed> $options
     * @return array{status: int, body: array<string, mixed>}
     */
    private function request(string $method, string $path, array $options = []): array
    {
        $handle = curl_init(rtrim($this->baseUrl, '/') . $path);
        if ($handle === false) {
            return ['status' => 502, 'body' => ['error' => 'ML service unavailable']];
        }
        curl_setopt_array($handle, $options + [
            CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => $this->timeout,
            CURLOPT_CONNECTTIMEOUT => 3,
        ]);
        $raw = curl_exec($handle);
        $status = (int) curl_getinfo($handle, CURLINFO_RESPONSE_CODE);
        curl_close($handle);
        if (!is_string($raw) || $status === 0) {
            return ['status' => 502, 'body' => ['error' => 'ML service unavailable']];
        }
        $decoded = json_decode($raw, true);

        return ['status' => $status, 'body' => is_array($decoded) ? $decoded : ['error' => 'Invalid ML service response']];
    }
}
