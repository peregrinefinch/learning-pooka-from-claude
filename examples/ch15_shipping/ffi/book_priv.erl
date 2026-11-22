-module(book_priv).
-export([dir/1]).
dir(App) ->
    case code:priv_dir(binary_to_atom(App)) of
        {error, _} -> {error, nil};
        Dir -> {ok, unicode:characters_to_binary(Dir)}
    end.
