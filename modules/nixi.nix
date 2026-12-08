{ config, lib, pkgs, ... }:
let nixi = pkgs.callPackage ../packages/nixi.nix { }; in {
  options.femboy.nixi.enable = lib.mkOption {
    type = lib.types.bool;
    default = true;
    description = "Install Nixi, the assistant and tutor, and start its per-user daemon at login.";
  };

  config = lib.mkIf config.femboy.nixi.enable {
    environment.systemPackages = [ nixi ];

    # A user service: the daemon only ever has the rights of the person using it.
    # NoNewPrivileges is deliberately not set, because privileged actions go
    # through pkexec, which always asks the human first.
    systemd.user.services.femboy-agentd = {
      description = "Nixi assistant daemon";
      wantedBy = [ "default.target" ];
      serviceConfig = {
        ExecStart = "${nixi}/bin/femboy-agentd";
        Restart = "on-failure";
        RestartSec = 3;
        Environment = "PATH=/run/wrappers/bin:/run/current-system/sw/bin";
        UMask = "0077";
      };
    };
  };
}
