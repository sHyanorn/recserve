package infratest

import (
	"net"
	"testing"
	"time"
)

// A connection that the proxy took away before it reached the server is no
// error of the test, which may have ended with its server by then: such an
// error after the end ends the whole test binary.
func TestProxyForgetsWhatItTookAway(t *testing.T) {
	server, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	p := NewProxy(t, server.Addr().String())
	if err := server.Close(); err != nil { // a connection to it now fails
		t.Fatal(err)
	}
	p.Slow(200 * time.Millisecond)
	c, err := net.Dial("tcp", p.Addr())
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close() //nolint:errcheck // the proxy has closed it
	accepted := func() bool {
		p.mu.Lock()
		defer p.mu.Unlock()
		return len(p.conns) == 1
	}
	for !accepted() {
		time.Sleep(time.Millisecond)
	}
	p.Refuse()
	time.Sleep(400 * time.Millisecond) // the proxy tries the server meanwhile, and says nothing
}
