package loggerx_test

import (
	"bufio"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// TestGoAPIMarkdown checks that docs/GoAPI.md is up to date with the doc
// comments: it runs the go:generate command of doc.go, gomarkdoc, with
// --check. After changing a doc comment or an example, run go generate.
func TestGoAPIMarkdown(t *testing.T) {
	if testing.Short() {
		t.Skip("runs gomarkdoc")
	}
	if _, err := os.Stat(filepath.Join("..", "..", "..", "docs")); err != nil {
		t.Skip("not in the project's repository:", err)
	}
	goCmd, err := exec.LookPath("go")
	if err != nil {
		t.Skip("no go command:", err)
	}
	args := goGenerateArgs(t, "doc.go")
	if len(args) < 3 || args[0] != "go" || args[1] != "run" {
		t.Fatalf("doc.go: got go:generate %q, want go run <tool>@<version> ...", args)
	}
	// args[1:3] is "run", "<tool>@<version>": run the tool alone first, so
	// that a tool that cannot be downloaded or built, e.g. offline, skips
	// the test rather than reporting the documentation out of date.
	tool := args[1:3]
	if out, err := exec.Command(goCmd, append(tool, "--help")...).CombinedOutput(); err != nil {
		t.Skipf("cannot run %s: %v\n%s", tool[1], err, out)
	}
	cmd := exec.Command(goCmd, append(args[1:], "--check")...)
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Errorf("docs/GoAPI.md is out of date, run go generate: %v\n%s", err, out)
	}
}

// goGenerateArgs returns the words of the go:generate directive of path.
func goGenerateArgs(t *testing.T, path string) []string {
	t.Helper()
	f, err := os.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	s := bufio.NewScanner(f)
	for s.Scan() {
		if rest, ok := strings.CutPrefix(s.Text(), "//go:generate "); ok {
			return strings.Fields(rest)
		}
	}
	if err := s.Err(); err != nil {
		t.Fatal(err)
	}
	t.Fatalf("%s has no go:generate directive", path)
	return nil
}
