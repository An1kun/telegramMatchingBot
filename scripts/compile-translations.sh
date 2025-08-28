#!/bin/bash
main() {
    pybabel compile -d locales -D messages
}


case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    # If executed on Windows
    main
    echo
    read -n 1 -s -r -p "Press any key to exit..."
    ;;
  *)
    # If executed on *nix
    main
esac
