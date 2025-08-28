#!/bin/bash
main() {
    pybabel extract -k _:1,1t -k _:1,2 -k __ -k _:1,2c,3c,4c,4t --input-dirs=./GeniusXBot -o locales/messages.pot
    pybabel update -d locales -D messages -i locales/messages.pot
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
