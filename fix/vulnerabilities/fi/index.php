<?php

define( 'DVWA_WEB_PAGE_TO_ROOT', '../../' );
require_once DVWA_WEB_PAGE_TO_ROOT . 'dvwa/includes/dvwaPage.inc.php';

dvwaPageStartup( array( 'authenticated' ) );

$page = dvwaPageNewGrab();
$page[ 'title' ]   = 'Vulnerability: File Inclusion' . $page[ 'title_separator' ].$page[ 'title' ];
$page[ 'page_id' ] = 'fi';
$page[ 'help_button' ]   = 'fi';
$page[ 'source_button' ] = 'fi';

dvwaDatabaseConnect();

$pages = [
    'include.php' => __DIR__ . '/include.php',
    'file1.php' => __DIR__ . '/file1.php',
    'file2.php' => __DIR__ . '/file2.php',
    'file3.php' => __DIR__ . '/file3.php',
];
$name = $_GET['page'] ?? 'include.php';
if (!is_string($name) || !isset($pages[$name])) {
    http_response_code(404);
    exit('File not found.');
}
include $pages[$name];

dvwaHtmlEcho( $page );

?>
