<?php

declare(strict_types=1);

namespace App;

interface MlClient
{
    /**
     * @param array<string, mixed> $features
     * @return array{status: int, body: array<string, mixed>}
     */
    public function predict(array $features): array;

    /** @return array{status: int, body: array<string, mixed>} */
    public function predictUpload(string $path, string $filename): array;

    public function isHealthy(): bool;
}
