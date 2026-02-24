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

  env.MLFLOW_TRACKING_URI = "http://127.0.0.1:5000";

  processes.mlflow.exec = "uv run mlflow server --host 127.0.0.1 --port 5000";
}
