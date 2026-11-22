-module(book_files).
-export([read/1]).
%% A thin wrapper that returns what its Pooka signature promises:
%% {ok, Binary} or {error, Binary}, never an atom.
read(Path) ->
    case file:read_file(Path) of
        {ok, Bytes} -> {ok, Bytes};
        {error, Reason} -> {error, atom_to_binary(Reason)}
    end.
