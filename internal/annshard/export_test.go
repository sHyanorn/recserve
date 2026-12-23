package annshard

import (
	"context"
	"time"

	"google.golang.org/grpc/connectivity"
)

// SetLapse sets how long a gateway's claim holds without a refresh, before
// the replica serves.
func (s *Server) SetLapse(d time.Duration) { s.lapse = d }

// WaitReady waits until gRPC reports every connection ready, which it does
// just after it takes the first calls on one, so that every search finds
// every replica.
func (c *Client) WaitReady() {
	for _, g := range c.shards {
		for _, r := range g.replicas {
			for st := r.conn.GetState(); st != connectivity.Ready; st = r.conn.GetState() {
				r.conn.WaitForStateChange(context.Background(), st)
			}
		}
	}
}

const (
	PrepareGrace = prepareGrace
	ClaimEvery   = claimEvery
)
