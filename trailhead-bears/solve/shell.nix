{ pkgs ? import <nixpkgs> {} }:

let
  python = pkgs.python3.withPackages (ps: with ps; [
    pymysql
    requests
  ]);
in
pkgs.mkShell {
  packages = with pkgs; [
    python
  ];

  shellHook = ''
    echo "trailhead-bears shell ready"
    echo "Python: $(python3 --version)"
  '';
}