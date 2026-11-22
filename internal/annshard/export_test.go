package annshard

import "time"

// SetLapse sets how long a gateway's claim holds without a refresh, before
// the replica serves.
func (s *Server) SetLapse(d time.Duration) { s.lapse = d }

const (
	PrepareGrace = prepareGrace
	ClaimEvery   = claimEvery
)
