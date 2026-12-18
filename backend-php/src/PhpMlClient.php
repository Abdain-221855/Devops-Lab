<?php

declare(strict_types=1);

namespace App;

use InvalidArgumentException;

/** Pure-PHP inference engine: no Python service is needed at runtime. */
final class PhpMlClient implements MlClient
{
    private const MAX_UPLOAD_ROWS = 100;

    public function __construct(private readonly LogisticModel $model)
    {
    }

    public function predict(array $features): array
    {
        try {
            $clean = FeatureValidator::validate($this->model->features(), $features);
        } catch (InvalidArgumentException $e) {
            return ['status' => 400, 'body' => ['error' => $e->getMessage()]];
        }

        return ['status' => 200, 'body' => $this->model->predict($clean)];
    }

    public function predictUpload(string $path, string $filename): array
    {
        if (!str_ends_with(strtolower($filename), '.csv')) {
            return ['status' => 400, 'body' => ['error' => 'Only CSV files are accepted']];
        }
        $handle = fopen($path, 'rb');
        if ($handle === false) {
            return ['status' => 400, 'body' => ['error' => 'Could not parse the uploaded CSV']];
        }
        $header = fgetcsv($handle, 0, ',', '"', '');
        if (!is_array($header) || $header === [null]) {
            fclose($handle);

            return ['status' => 400, 'body' => ['error' => 'The uploaded CSV has no rows']];
        }
        $header = array_map(static fn (?string $h): string => trim((string) $h), $header);
        $missing = array_values(array_diff($this->model->features(), $header));
        if ($missing !== []) {
            fclose($handle);

            return ['status' => 400, 'body' => ['error' => 'Missing required columns: ' . implode(', ', $missing)]];
        }

        $predictions = [];
        $row = 0;
        while (($cells = fgetcsv($handle, 0, ',', '"', '')) !== false) {
            if ($cells === [null]) {
                continue;
            }
            $row++;
            if ($row > self::MAX_UPLOAD_ROWS) {
                fclose($handle);

                return ['status' => 400, 'body' => ['error' => 'A maximum of 100 rows is accepted per upload']];
            }
            $assoc = array_combine($header, array_pad(array_slice($cells, 0, count($header)), count($header), ''));
            $record = array_intersect_key($assoc, array_flip($this->model->features()));
            try {
                $clean = FeatureValidator::validate($this->model->features(), $record);
            } catch (InvalidArgumentException $e) {
                fclose($handle);

                return ['status' => 400, 'body' => ['error' => "Row $row: " . $e->getMessage()]];
            }
            $result = $this->model->predict($clean);
            $predictions[] = ['row' => $row, 'prediction' => $result['prediction'], 'probability_satisfied' => $result['probability_satisfied']];
        }
        fclose($handle);
        if ($predictions === []) {
            return ['status' => 400, 'body' => ['error' => 'The uploaded CSV has no rows']];
        }

        return ['status' => 200, 'body' => ['count' => count($predictions), 'predictions' => $predictions]];
    }

    public function isHealthy(): bool
    {
        return true;
    }
}
