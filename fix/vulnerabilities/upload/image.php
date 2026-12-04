<?php
/** Store only a decoded image. The server controls both the name and the encoding. */
function storeImage(array $upload, string $directory): ?string {
    $source = $upload['tmp_name'] ?? null;
    if (($upload['error'] ?? null) !== UPLOAD_ERR_OK || !is_string($source) || !is_uploaded_file($source)) {
        return null;
    }
    if (filesize($source) >= 100000) {
        return null;
    }
    $info = @getimagesize($source);
    if (!$info || !in_array($info[2], [IMAGETYPE_JPEG, IMAGETYPE_PNG], true)
        || $info[0] * $info[1] > 4000000) {
        return null;
    }
    $jpeg = $info[2] === IMAGETYPE_JPEG;
    $image = $jpeg ? @imagecreatefromjpeg($source) : @imagecreatefrompng($source);
    if ($image === false) {
        return null;
    }
    imagesavealpha($image, true);
    $name = bin2hex(random_bytes(16)) . ($jpeg ? '.jpg' : '.png');
    $path = $directory . DIRECTORY_SEPARATOR . $name;
    $stream = @fopen($path, 'xb');
    if (!$stream) {
        return null;
    }
    $ok = $jpeg ? imagejpeg($image, $stream, 90) : imagepng($image, $stream);
    $closed = fclose($stream);
    if (!$ok || !$closed || filesize($path) === 0) {
        unlink($path);
        return null;
    }
    return $name;
}
