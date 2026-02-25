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

  dotenv.enable = true;

  processes.mlflow.exec = "./scripts/dev/mlflow.sh";

  scripts.seed = {
    exec = "./scripts/dev/seed.sh";
    description = "Seed default resources for development (run after devenv up)";
  };

  scripts.chatbot = {
    exec = "uv run --project apps/chatbot streamlit run apps/chatbot/app.py --server.headless=true";
    description = "Run Streamlit chatbot (MLflow gateway)";
  };
}
