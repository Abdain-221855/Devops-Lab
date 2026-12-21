<?php
// Bulk parity check: compares the native PHP model with scikit-learn probabilities for a JSON file of rows.
// Usage: php backend-php/tests/parity_bulk.php <rows_and_probabilities.json>   (see ml-service/php_parity_check.py)
declare(strict_types=1);
spl_autoload_register(static function (string $class): void {
    $file = __DIR__ . '/../src/' . str_replace('App\\', '', $class) . '.php';
    if (is_file($file)) { require $file; }
});
$data = json_decode((string) file_get_contents($argv[1]), true);
$client = new App\PhpMlClient(App\LogisticModel::fromFile(__DIR__ . '/../data/model.json'));
$max = 0.0; $rejected = 0;
foreach ($data['rows'] as $i => $row) {
    $out = $client->predict($row);
    if ($out['status'] !== 200) { $rejected++; continue; }
    $max = max($max, abs($out['body']['probability_satisfied'] - $data['p'][$i]));
}
printf("rows=%d rejected=%d max_abs_diff=%.3e\n", count($data['rows']), $rejected, $max);
