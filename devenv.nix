{ pkgs, lib, config, inputs, ... }:

{
  env.GREET = "🚀 Welcome to the Hockey Insights Platform development environment!";

  packages = [ 
    pkgs.git 
    pkgs.uv
  ];

  languages.python = {
    enable = true;
    version = "3.11";
  };

  enterShell = ''
    echo $GREET
    echo "💡 Run 'uv venv' to create a virtual environment if needed."
  '';

  # You can configure processes here to be run with `devenv up`
  # processes.example.exec = "echo 'Replace me with a real service!' && sleep 3600";
}
