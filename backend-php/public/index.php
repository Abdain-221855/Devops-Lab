<?php

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use App\App;
use App\Database;
use App\HttpMlClient;
use App\Request;

$dataDir = getenv('DATA_DIR') ?: __DIR__ . '/../var';
if (!is_dir($dataDir)) {
    mkdir($dataDir, 0775, true);
}
$db = Database::connect('sqlite:' . $dataDir . '/app.sqlite');
Database::seedCatalog($db, __DIR__ . '/../data/catalog_seed.json');

$origins = array_values(array_filter(array_map('trim', explode(',', getenv('CORS_ALLOWED_ORIGINS') ?: ''))));
$ml = new HttpMlClient(getenv('ML_SERVICE_URL') ?: 'http://ml-service:5000');

(new App($db, $ml, $origins))->handle(Request::fromGlobals())->send();
