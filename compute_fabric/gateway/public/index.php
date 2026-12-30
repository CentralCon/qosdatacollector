<?php
declare(strict_types=1);

/**
 * SEED Compute Fabric gateway foundation.
 * HTTPS termination is expected at the trusted reverse proxy.
 * This endpoint exposes metadata only; it never executes shell or arbitrary SQL.
 */

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function respond(int $status, array $body): never
{
    http_response_code($status);
    echo json_encode($body, JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
    exit;
}

if (($_SERVER['HTTPS'] ?? '') !== 'on' && ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') !== 'https') {
    respond(400, ['ok' => false, 'error' => 'https_required']);
}

$expected = trim((string) getenv('SEED_GATEWAY_TOKEN'));
if ($expected === '') {
    respond(503, ['ok' => false, 'error' => 'gateway_not_configured']);
}

$provided = '';
$auth = (string) ($_SERVER['HTTP_AUTHORIZATION'] ?? '');
if (preg_match('/^Bearer\s+(.+)$/i', $auth, $matches) === 1) {
    $provided = trim($matches[1]);
}
if ($provided === '' || !hash_equals($expected, $provided)) {
    respond(401, ['ok' => false, 'error' => 'unauthorized']);
}

$method = strtoupper((string) ($_SERVER['REQUEST_METHOD'] ?? 'GET'));
$path = parse_url((string) ($_SERVER['REQUEST_URI'] ?? '/'), PHP_URL_PATH) ?: '/';

if ($method === 'GET' && $path === '/health') {
    respond(200, [
        'ok' => true,
        'service' => 'seed-compute-fabric-gateway',
        'mode' => 'metadata-only',
        'main3_integration' => 'not-connected',
    ]);
}

if ($method === 'GET' && $path === '/servers') {
    $raw = (string) getenv('SEED_SERVER_REGISTRY_JSON');
    if ($raw === '') {
        respond(503, ['ok' => false, 'error' => 'server_registry_not_configured']);
    }
    try {
        $servers = json_decode($raw, true, 32, JSON_THROW_ON_ERROR);
    } catch (JsonException) {
        respond(503, ['ok' => false, 'error' => 'server_registry_invalid']);
    }
    if (!is_array($servers) || !array_is_list($servers)) {
        respond(503, ['ok' => false, 'error' => 'server_registry_invalid']);
    }

    // Return only non-secret inventory fields. Never return secret references.
    $safe = [];
    foreach ($servers as $server) {
        if (!is_array($server)) {
            continue;
        }
        $safe[] = [
            'id' => (string) ($server['id'] ?? ''),
            'name' => (string) ($server['name'] ?? ''),
            'capabilities' => is_array($server['capabilities'] ?? null) ? $server['capabilities'] : [],
            'sql_engine' => (string) ($server['sql_engine'] ?? 'unknown'),
            'state' => (string) ($server['state'] ?? 'unverified'),
        ];
    }
    respond(200, ['ok' => true, 'servers' => $safe]);
}

header('Allow: GET');
respond(404, ['ok' => false, 'error' => 'not_found']);
