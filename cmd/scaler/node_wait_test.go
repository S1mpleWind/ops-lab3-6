package main

import (
	"testing"
	"time"
)

func TestNodeWaitCapacityBoundary(t *testing.T) {
	for _, tc := range []struct {
		slots, reserved int
		want            time.Duration
	}{{0, 8, 0}, {2, 0, 0}, {2, 1, 0}, {2, 2, 240 * time.Second}, {2, 3, 240 * time.Second}} {
		if got := nodeWait(tc.slots, tc.reserved, 240*time.Second); got != tc.want {
			t.Fatalf("slots=%d reserved=%d got=%s want=%s", tc.slots, tc.reserved, got, tc.want)
		}
	}
}
func TestNodeWaitRejectsNegativeOptions(t *testing.T) {
	for _, o := range []options{{NodeSlots: -1}, {NodeDelay: -time.Second}} {
		if o.check() == nil {
			t.Fatal("negative node capacity settings accepted")
		}
	}
}
