<?php

declare(strict_types=1);

namespace Tests;

use App\MlClient;

final class FakeMl implements MlClient
{
    public int $calls = 0;

    public function predict(array $features): array
    {
        $this->calls++;
        if (!isset($features['Age'])) {
            return ['status' => 400, 'body' => ['error' => 'Missing required fields: Age']];
        }

        return ['status' => 200, 'body' => [
            'prediction' => 'satisfied',
            'probability_satisfied' => 0.91,
            'explanation' => [['feature' => 'num__Online boarding', 'contribution' => 0.4]],
        ]];
    }

    public function predictUpload(string $path, string $filename): array
    {
        return ['status' => 200, 'body' => ['count' => 1, 'predictions' => []]];
    }

    public function isHealthy(): bool
    {
        return true;
    }
}
