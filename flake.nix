{
  inputs = {
    nix-ros-overlay.url = "github:lopsided98/nix-ros-overlay/master";
    nixpkgs.follows = "nix-ros-overlay/nixpkgs"; # IMPORTANT!!!
  };
  outputs =
    {
      self,
      nix-ros-overlay,
      nixpkgs,
    }:
    nix-ros-overlay.inputs.flake-utils.lib.eachDefaultSystem (
      system:
      let
        pkgs = import nixpkgs {
          inherit system;
          overlays = [ nix-ros-overlay.overlays.default ];
        };

        rosPkgs = (pkgs.rosPackages.lyrical).overrideScope (
          self: super: {
            # Fixes https://github.com/ros/joint_state_publisher/issues/105
            joint-state-publisher = super.joint-state-publisher.overrideAttrs (oldAttrs: {
              patches = (oldAttrs.patches or [ ]) ++ [
                (pkgs.fetchpatch {
                  url = "https://github.com/ros/joint_state_publisher/commit/f3fa4de567ea522c9c6fb870cbd5dba569bb5f7b.patch";
                  sha256 = "sha256-eSbG9vVGjXxSJPQBedComEM6Ty93okov1vEBuy7rN94=";
                  stripLen = 1;
                  includes = [ "joint_state_publisher/joint_state_publisher.py" ];
                })
              ];
            });
          }
        );

        devTools = with pkgs; [
          bun
          colcon
          commitlint
          gcc
          gh
          git
          git-lfs
          prek
          prettier
        ];

        rosEnv = with rosPkgs; buildEnv {
          underlay = true;
          paths =
            [
              ament-cmake-core
              ament-lint-common
              ros-core

              # Dependencies from package.xml files
              ament-cmake
              controller-manager
              gz-ros2-control
              joint-state-broadcaster
              joint-state-topic-hardware-interface
              mecanum-drive-controller
              nav2-behaviors
              nav2-bt-navigator
              nav2-collision-monitor
              nav2-controller
              nav2-lifecycle-manager
              nav2-mppi-controller
              nav2-navfn-planner
              nav2-planner
              nav2-rviz-plugins
              nav2-smoother
              nav2-velocity-smoother
              nav2-waypoint-follower
              pid-controller
              rclcpp-components
              robot-state-publisher
              ros-gz-bridge
              ros-gz-sim
              ros2launch
              rviz2
              sdformat-urdf
              slam-toolbox
              xacro

              # micro_ros_agent dependencies
              pkgs.fmt_9
              micro-ros-msgs
              rcutils
              rmw
              rmw-dds-common
              rmw-fastrtps-shared-cpp

              # Tools
              joint-state-publisher-gui
              plotjuggler-ros
              pkgs.qt6Packages.wayqt
              ros2controlcli
              rqt-common-plugins
            ];
        };
      in
      {
        formatter = pkgs.nixfmt-tree;
        legacyPackages = rosPkgs;

        devShells.default = pkgs.mkShell.override { stdenv = pkgs.clangStdenv; } {
          name = "variobot";
          strictDeps = true;
          packages = devTools ++ [ rosEnv ];
          buildInputs = [ rosEnv ];

          LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [ pkgs.mesa ];
        };
      }
    );
  nixConfig = {
    extra-substituters = [
      "https://spikonado.cachix.org"
      "https://ros.cachix.org"
      "https://attic.iid.ciirc.cvut.cz/ros"
    ];
    extra-trusted-public-keys = [
      "spikonado.cachix.org-1:MwA4hqRN0+DdP7/UnTn0yvJgVu65S1S0QVnAnsguev4="
      "ros.cachix.org-1:dSyZxI8geDCJrwgvCOHDoAfOm5sV1wCPjBkKL+38Rvo="
      "ros:JR95vUYsShSqfA1VTYoFt1Nz6uXasm5QrcOsGry9f6Q="
    ];
  };
}
