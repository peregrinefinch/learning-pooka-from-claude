-module(book_cwd).
-export([within/2]).
%% Run Work with another working directory, then restore it.
within(Dir, Work) ->
    {ok, Old} = file:get_cwd(),
    ok = file:set_cwd(binary_to_list(Dir)),
    try Work() after file:set_cwd(Old) end.
