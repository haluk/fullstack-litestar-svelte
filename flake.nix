{
  description = "fullstack-litestar-svelte template development environment";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = [
            pkgs.python314
            pkgs.uv
            pkgs.bun
            pkgs.just
            pkgs.git
          ];

          UV_PYTHON_DOWNLOADS = "never";
          shellHook = ''
            export UV_PYTHON="${pkgs.python314}/bin/python"
          '';
        };
      });
    };
}
