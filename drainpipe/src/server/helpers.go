package main

import "time"

func min(left, right int) int {
	if left < right {
		return left
	}
	return right
}

func minTime(left, right time.Time) time.Time {
	if left.Before(right) {
		return left
	}
	return right
}