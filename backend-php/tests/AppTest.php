<?php

declare(strict_types=1);

namespace Tests;

use App\App;
use App\Database;
use App\Request;
use PHPUnit\Framework\TestCase;

final class AppTest extends TestCase
{
    private App $app;
    private FakeMl $ml;

    protected function setUp(): void
    {
        $db = Database::connect('sqlite::memory:');
        Database::seedCatalog($db, __DIR__ . '/../data/catalog_seed.json');
        $this->ml = new FakeMl();
        $this->app = new App($db, $this->ml, ['http://localhost:4200']);
    }

    /**
     * @param array<string, mixed>|null $json
     * @param array<string, string> $headers
     * @param array<string, string> $query
     * @return array{int, array<string, mixed>}
     */
    private function call(string $method, string $path, ?array $json = null, array $headers = [], array $query = []): array
    {
        $response = $this->app->handle(new Request($method, $path, $headers, $query, $json));
        $body = json_decode((string) json_encode($response->body), true);

        return [$response->status, is_array($body) ? $body : []];
    }

    /** @return array<string, string> */
    private function login(): array
    {
        $this->call('POST', '/api/auth/register', ['name' => 'Ada', 'email' => 'ada@example.com', 'password' => 'correct-horse']);
        [, $body] = $this->call('POST', '/api/auth/login', ['email' => 'ada@example.com', 'password' => 'correct-horse']);

        return ['authorization' => 'Bearer ' . $body['token']];
    }

    public function testHealth(): void
    {
        [$status, $body] = $this->call('GET', '/api/health');
        $this->assertSame(200, $status);
        $this->assertSame('up', $body['ml_service']);
    }

    public function testRegisterValidatesAndRejectsDuplicates(): void
    {
        [$status] = $this->call('POST', '/api/auth/register', ['name' => 'A', 'email' => 'bad', 'password' => 'longenough']);
        $this->assertSame(422, $status);
        [$status] = $this->call('POST', '/api/auth/register', ['name' => 'A', 'email' => 'a@example.com', 'password' => 'short']);
        $this->assertSame(422, $status);
        [$status] = $this->call('POST', '/api/auth/register', ['name' => 'A', 'email' => 'a@example.com', 'password' => 'longenough']);
        $this->assertSame(201, $status);
        [$status] = $this->call('POST', '/api/auth/register', ['name' => 'A', 'email' => 'a@example.com', 'password' => 'longenough']);
        $this->assertSame(409, $status);
    }

    public function testLoginRejectsWrongPasswordAndAuthorizesToken(): void
    {
        $headers = $this->login();
        [$status] = $this->call('POST', '/api/auth/login', ['email' => 'ada@example.com', 'password' => 'wrong-password']);
        $this->assertSame(401, $status);
        [$status, $body] = $this->call('GET', '/api/auth/me', null, $headers);
        $this->assertSame(200, $status);
        $this->assertSame('ada@example.com', $body['user']['email']);
        $this->call('POST', '/api/auth/logout', null, $headers);
        [$status] = $this->call('GET', '/api/auth/me', null, $headers);
        $this->assertSame(401, $status);
    }

    public function testCatalogListFilterAndDetail(): void
    {
        [$status, $body] = $this->call('GET', '/api/catalog', null, [], ['per_page' => '5']);
        $this->assertSame(200, $status);
        $this->assertSame(60, $body['total']);
        $this->assertCount(5, $body['items']);
        [, $filtered] = $this->call('GET', '/api/catalog', null, [], ['class' => 'Business']);
        $this->assertLessThan(60, $filtered['total']);
        [$status, $detail] = $this->call('GET', '/api/catalog/1');
        $this->assertSame(200, $status);
        $this->assertArrayHasKey('Age', $detail['features']);
        [$status] = $this->call('GET', '/api/catalog/9999');
        $this->assertSame(404, $status);
    }

    public function testSubmissionsRequireAuthAndStoreResults(): void
    {
        [$status] = $this->call('POST', '/api/submissions', ['catalog_id' => 1]);
        $this->assertSame(401, $status);

        $headers = $this->login();
        [$status, $body] = $this->call('POST', '/api/submissions', ['catalog_id' => 1], $headers);
        $this->assertSame(201, $status);
        $this->assertSame('satisfied', $body['prediction']);
        $this->assertSame(1, $this->ml->calls);

        [, $list] = $this->call('GET', '/api/submissions', null, $headers);
        $this->assertCount(1, $list['items']);
        [$status, $detail] = $this->call('GET', '/api/submissions/' . $body['id'], null, $headers);
        $this->assertSame(200, $status);
        $this->assertSame(1, $detail['catalog_id']);
    }

    public function testMlErrorsPassThroughAndAreNotStored(): void
    {
        $headers = $this->login();
        [$status] = $this->call('POST', '/api/submissions', ['features' => ['Gender' => 'Male']], $headers);
        $this->assertSame(400, $status);
        [, $list] = $this->call('GET', '/api/submissions', null, $headers);
        $this->assertSame([], $list['items']);
    }

    public function testCorsPreflightAllowsOnlyConfiguredOrigin(): void
    {
        $allowed = $this->app->handle(new Request('OPTIONS', '/api/predict', ['origin' => 'http://localhost:4200']));
        $this->assertSame(204, $allowed->status);
        $this->assertSame('http://localhost:4200', $allowed->headers['Access-Control-Allow-Origin']);
        $blocked = $this->app->handle(new Request('OPTIONS', '/api/predict', ['origin' => 'http://evil.example']));
        $this->assertArrayNotHasKey('Access-Control-Allow-Origin', $blocked->headers);
    }

    public function testCatalogCrudIsOwnerScoped(): void
    {
        $owner = $this->login();
        [$status] = $this->call('POST', '/api/catalog', ['features' => ['Age' => 30, 'Class' => 'Eco', 'Type of Travel' => 'Personal Travel']]);
        $this->assertSame(401, $status);
        [$status] = $this->call('POST', '/api/catalog', ['features' => ['Class' => 'Eco']], $owner);
        $this->assertSame(400, $status, 'invalid features are rejected by the model service');
        [$status] = $this->call('POST', '/api/catalog', ['features' => ['Age' => 30], 'actual_label' => 'maybe'], $owner);
        $this->assertSame(422, $status);

        [$status, $created] = $this->call('POST', '/api/catalog', ['features' => ['Age' => 30, 'Class' => 'Eco', 'Type of Travel' => 'Personal Travel'], 'actual_label' => 'satisfied'], $owner);
        $this->assertSame(201, $status);
        $id = $created['id'];
        $this->assertSame('Eco', $created['class']);

        [$status, $updated] = $this->call('PUT', '/api/catalog/' . $id, ['actual_label' => 'neutral or dissatisfied'], $owner);
        $this->assertSame(200, $status);
        $this->assertSame('neutral or dissatisfied', $updated['actual_label']);

        $this->call('POST', '/api/auth/register', ['name' => 'Bob', 'email' => 'bob@example.com', 'password' => 'another-pass']);
        [, $login] = $this->call('POST', '/api/auth/login', ['email' => 'bob@example.com', 'password' => 'another-pass']);
        $other = ['authorization' => 'Bearer ' . $login['token']];
        [$status] = $this->call('DELETE', '/api/catalog/' . $id, null, $other);
        $this->assertSame(403, $status);
        [$status] = $this->call('DELETE', '/api/catalog/1', null, $owner);
        $this->assertSame(403, $status, 'seeded records are read-only');

        [$status] = $this->call('DELETE', '/api/catalog/' . $id, null, $owner);
        $this->assertSame(200, $status);
        [$status] = $this->call('GET', '/api/catalog/' . $id);
        $this->assertSame(404, $status);
        [$status] = $this->call('DELETE', '/api/catalog/' . $id, null, $owner);
        $this->assertSame(404, $status);
    }

    public function testUnknownRouteIs404(): void
    {
        [$status] = $this->call('GET', '/api/nope');
        $this->assertSame(404, $status);
    }
}
