<?php

declare(strict_types=1);

namespace App;

use RuntimeException;

/**
 * Native PHP scoring of the research model: standardize numerics, one-hot encode categoricals,
 * apply logistic-regression coefficients. Parameters are exported from the scikit-learn pipeline
 * (ml-service/export_php_model.py) so predictions match the Python model.
 */
final class LogisticModel
{
    /**
     * @param list<string> $numeric
     * @param list<float> $means
     * @param list<float> $scales
     * @param array<string, list<string>> $categories
     * @param list<string> $featureNames
     * @param list<float> $coefficients
     * @param array<string, mixed> $metadata
     */
    public function __construct(
        private readonly array $numeric,
        private readonly array $means,
        private readonly array $scales,
        private readonly array $categories,
        private readonly array $featureNames,
        private readonly array $coefficients,
        private readonly float $intercept,
        private readonly array $metadata,
    ) {
    }

    public static function fromFile(string $path): self
    {
        $raw = is_file($path) ? file_get_contents($path) : false;
        $data = $raw === false ? null : json_decode($raw, true);
        if (!is_array($data)) {
            throw new RuntimeException("Model file not found or invalid: $path");
        }

        return new self(
            $data['numeric_features'],
            array_map('floatval', $data['numeric_means']),
            array_map('floatval', $data['numeric_scales']),
            $data['categories'],
            $data['feature_names'],
            array_map('floatval', $data['coefficients']),
            (float) $data['intercept'],
            [
                'model' => $data['model'],
                'engine' => 'php-native',
                'training_rows' => $data['training_rows'],
                'positive_label' => $data['positive_label'],
                'features' => $data['features'],
            ],
        );
    }

    /** @return list<string> */
    public function features(): array
    {
        /** @var list<string> $features */
        $features = $this->metadata['features'];

        return $features;
    }

    /** @return array<string, mixed> */
    public function metadata(): array
    {
        return $this->metadata;
    }

    /**
     * @param array<string, string|int|float> $record validated record
     * @return array{prediction: string, probability_satisfied: float, decision_threshold: float, explanation: list<array{feature: string, contribution: float}>, model: array<string, mixed>}
     */
    public function predict(array $record): array
    {
        $vector = [];
        foreach ($this->numeric as $i => $name) {
            $vector[] = ((float) $record[$name] - $this->means[$i]) / $this->scales[$i];
        }
        foreach ($this->categories as $name => $values) {
            foreach ($values as $value) {
                $vector[] = $record[$name] === $value ? 1.0 : 0.0;
            }
        }

        $z = $this->intercept;
        $contributions = [];
        foreach ($vector as $i => $x) {
            $term = $x * $this->coefficients[$i];
            $contributions[$this->featureNames[$i]] = $term;
            $z += $term;
        }
        $probability = $z >= 0 ? 1.0 / (1.0 + exp(-$z)) : exp($z) / (1.0 + exp($z));

        uasort($contributions, static fn (float $a, float $b): int => abs($b) <=> abs($a));
        $top = [];
        foreach (array_slice($contributions, 0, 5, true) as $name => $value) {
            $top[] = ['feature' => (string) $name, 'contribution' => $value];
        }

        return [
            'prediction' => $probability >= 0.5 ? 'satisfied' : 'neutral or dissatisfied',
            'probability_satisfied' => $probability,
            'decision_threshold' => 0.5,
            'explanation' => $top,
            'model' => $this->metadata,
        ];
    }
}
