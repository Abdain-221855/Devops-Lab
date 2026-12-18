<?php

declare(strict_types=1);

namespace App;

use InvalidArgumentException;

/** Validates one passenger record: required fields, categorical sets, numeric bounds, integer ratings. */
final class FeatureValidator
{
    private const CATEGORICALS = [
        'Gender' => ['Male', 'Female'],
        'Customer Type' => ['Loyal Customer', 'disloyal Customer'],
        'Type of Travel' => ['Personal Travel', 'Business travel'],
        'Class' => ['Eco', 'Eco Plus', 'Business'],
    ];
    private const NUMERIC_BOUNDS = [
        'Age' => [7, 85],
        'Flight Distance' => [31, 4983],
        'Departure Delay in Minutes' => [0, 1592],
        'Arrival Delay in Minutes' => [0, 1584],
    ];
    private const RATINGS = [
        'Inflight wifi service', 'Departure/Arrival time convenient', 'Ease of Online booking',
        'Gate location', 'Food and drink', 'Online boarding', 'Seat comfort',
        'Inflight entertainment', 'On-board service', 'Leg room service', 'Baggage handling',
        'Checkin service', 'Inflight service', 'Cleanliness',
    ];

    /**
     * @param list<string> $required feature names in model order
     * @param array<mixed> $payload
     * @return array<string, string|int|float>
     */
    public static function validate(array $required, array $payload): array
    {
        $missing = array_values(array_diff($required, array_keys($payload)));
        if ($missing !== []) {
            throw new InvalidArgumentException('Missing required fields: ' . implode(', ', $missing));
        }
        $unknown = array_values(array_diff(array_map('strval', array_keys($payload)), $required));
        if ($unknown !== []) {
            throw new InvalidArgumentException('Unknown fields: ' . implode(', ', $unknown));
        }

        $clean = [];
        foreach (self::CATEGORICALS as $name => $allowed) {
            $value = $payload[$name];
            if (!is_string($value) || !in_array($value, $allowed, true)) {
                $sorted = $allowed;
                sort($sorted);
                throw new InvalidArgumentException("Invalid $name; expected one of: " . implode(', ', $sorted));
            }
            $clean[$name] = $value;
        }
        foreach (self::NUMERIC_BOUNDS as $name => [$min, $max]) {
            $value = self::number($payload[$name], $name);
            if ($value < $min || $value > $max) {
                throw new InvalidArgumentException("$name must be between $min and $max");
            }
            $clean[$name] = $value;
        }
        foreach (self::RATINGS as $name) {
            $value = self::number($payload[$name], $name);
            $min = $name === 'Baggage handling' ? 1 : 0;
            if ($value < $min || $value > 5 || floor($value) !== $value) {
                throw new InvalidArgumentException("$name must be an integer from $min to 5");
            }
            $clean[$name] = (int) $value;
        }

        return $clean;
    }

    private static function number(mixed $value, string $name): float
    {
        if (is_bool($value) || !is_numeric($value) || is_nan((float) $value) || is_infinite((float) $value)) {
            throw new InvalidArgumentException("$name must be a number");
        }

        return (float) $value;
    }
}
