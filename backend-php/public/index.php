<?php

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use App\App;
use App\Database;
use App\HttpMlClient;
use App\LogisticModel;
use App\PhpMlClient;
use App\Request;

$dataDir = getenv('DATA_DIR') ?: __DIR__ . '/../var';
if (!is_dir($dataDir)) {
    mkdir($dataDir, 0775, true);
}
$db = Database::connect('sqlite:' . $dataDir . '/app.sqlite');
Database::seedCatalog($db, __DIR__ . '/../data/catalog_seed.json');

$origins = array_values(array_filter(array_map('trim', explode(',', getenv('CORS_ALLOWED_ORIGINS') ?: ''))));
// MODEL_ENGINE=php (default): score natively in PHP. MODEL_ENGINE=http: call the optional Python service.
$ml = (getenv('MODEL_ENGINE') ?: 'php') === 'http'
    ? new HttpMlClient(getenv('ML_SERVICE_URL') ?: 'http://ml-service:5000')
    : new PhpMlClient(LogisticModel::fromFile(getenv('MODEL_PATH') ?: __DIR__ . '/../data/model.json'));

(new App($db, $ml, $origins))->handle(Request::fromGlobals())->send();
