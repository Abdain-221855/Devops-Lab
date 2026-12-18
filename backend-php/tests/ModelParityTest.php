<?php

declare(strict_types=1);

namespace Tests;

use App\LogisticModel;
use App\PhpMlClient;
use PHPUnit\Framework\TestCase;

/** The native PHP model must reproduce scikit-learn's probabilities (reference fixtures). */
final class ModelParityTest extends TestCase
{
    private PhpMlClient $client;

    protected function setUp(): void
    {
        $this->client = new PhpMlClient(LogisticModel::fromFile(__DIR__ . '/../data/model.json'));
    }

    public function testMatchesScikitLearnReferencePredictions(): void
    {
        $cases = json_decode((string) file_get_contents(__DIR__ . '/fixtures/expected_predictions.json'), true);
        $this->assertCount(25, $cases);
        foreach ($cases as $i => $case) {
            $result = $this->client->predict($case['features']);
            $this->assertSame(200, $result['status'], "case $i");
            $this->assertEqualsWithDelta($case['probability_satisfied'], $result['body']['probability_satisfied'], 1e-9, "case $i");
        }
    }

    public function testValidationMirrorsTheModelService(): void
    {
        $features = json_decode((string) file_get_contents(__DIR__ . '/fixtures/expected_predictions.json'), true)[0]['features'];
        $this->assertSame(400, $this->client->predict(['Age' => 35])['status']);
        $bad = $features;
        $bad['Age'] = 500;
        $this->assertStringContainsString('Age must be between', $this->client->predict($bad)['body']['error']);
        $bad = $features;
        $bad['Class'] = 'First';
        $this->assertStringContainsString('Invalid Class', $this->client->predict($bad)['body']['error']);
        $bad = $features;
        $bad['Baggage handling'] = 0;
        $this->assertStringContainsString('integer from 1 to 5', $this->client->predict($bad)['body']['error']);
        $bad = $features;
        $bad['extra'] = 1;
        $this->assertStringContainsString('Unknown fields', $this->client->predict($bad)['body']['error']);
    }

    public function testExplanationAndLabelAreReturned(): void
    {
        $features = json_decode((string) file_get_contents(__DIR__ . '/fixtures/expected_predictions.json'), true)[0]['features'];
        $body = $this->client->predict($features)['body'];
        $this->assertCount(5, $body['explanation']);
        $this->assertContains($body['prediction'], ['satisfied', 'neutral or dissatisfied']);
        $this->assertSame('php-native', $body['model']['engine']);
    }

    public function testCsvUploadScoresRowsAndRejectsBadInput(): void
    {
        $cases = json_decode((string) file_get_contents(__DIR__ . '/fixtures/expected_predictions.json'), true);
        $path = tempnam(sys_get_temp_dir(), 'csv');
        $fh = fopen($path, 'wb');
        fputcsv($fh, array_keys($cases[0]['features']), ',', '"', '');
        fputcsv($fh, array_values($cases[0]['features']), ',', '"', '');
        fputcsv($fh, array_values($cases[1]['features']), ',', '"', '');
        fclose($fh);
        $ok = $this->client->predictUpload($path, 'rows.csv');
        $this->assertSame(200, $ok['status']);
        $this->assertSame(2, $ok['body']['count']);
        $this->assertEqualsWithDelta($cases[1]['probability_satisfied'], $ok['body']['predictions'][1]['probability_satisfied'], 1e-9);
        $this->assertSame(400, $this->client->predictUpload($path, 'rows.txt')['status']);
        file_put_contents($path, "Age\n30\n");
        $this->assertStringContainsString('Missing required columns', $this->client->predictUpload($path, 'x.csv')['body']['error']);
        unlink($path);
    }
}
