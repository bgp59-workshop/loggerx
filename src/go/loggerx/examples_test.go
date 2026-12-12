package loggerx_test

import (
	"os"
	"os/exec"
	"path/filepath"
	"testing"
)

// TestExamples builds and runs every example of specs/examples.md, which
// must exit with status 0, so that none drifts from the API; go test ./...
// runs the tests of the capture example too.
func TestExamples(t *testing.T) {
	if testing.Short() {
		t.Skip("builds every example")
	}
	goCmd, err := exec.LookPath("go")
	if err != nil {
		t.Skip("no go command:", err)
	}
	dirs, err := filepath.Glob(filepath.Join("examples", "*"))
	if err != nil {
		t.Fatal(err)
	}
	if len(dirs) != 7 {
		t.Errorf("got %d examples, want the 7 of specs/examples.md: %v", len(dirs), dirs)
	}
	for _, dir := range dirs {
		t.Run(filepath.Base(dir), func(t *testing.T) {
			cmd := exec.Command(goCmd, "run", "./"+filepath.ToSlash(dir))
			cmd.Stderr = os.Stderr
			out, err := cmd.Output()
			if err != nil {
				t.Fatalf("got %v, want status 0; stdout:\n%s", err, out)
			}
		})
	}
}
