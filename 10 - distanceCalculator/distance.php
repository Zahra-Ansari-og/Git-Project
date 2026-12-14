<?php

header("Content-Type: text/plain; charset=UTF-8");

// Check whether all coordinates are provided
$parameters = ["x1", "y1", "x2", "y2"];

foreach ($parameters as $parameter) {
    if (!isset($_GET[$parameter]) || !is_numeric($_GET[$parameter])) {
        http_response_code(400);
        exit("Error: Please provide four valid numeric coordinates.");
    }
}

// Get coordinates from URL
$x1 = (float) $_GET["x1"];
$y1 = (float) $_GET["y1"];
$x2 = (float) $_GET["x2"];
$y2 = (float) $_GET["y2"];

// Calculate Euclidean distance
$distance = sqrt(pow($x2 - $x1, 2) +  pow($y2 - $y1, 2));

// Display result
echo "Point A: ($x1, $y1)\n";
echo "Point B: ($x2, $y2)\n";
echo "Distance: " . $distance;
?>