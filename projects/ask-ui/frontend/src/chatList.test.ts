import {describe, expect, it} from 'vitest';

import {FIRST_CHAT, addChat, askedIn, type Chat} from './chatList';

// The list of chats at the left. It lives in the page: a reload starts again with one empty chat.
describe('the first chat', () => {
  it('is empty and uses the tab\'s own session', () => {
    expect(FIRST_CHAT).toEqual({id: '', title: 'New chat', asked: false});
  });
});

describe('pressing "+ New chat"', () => {
  it('adds an empty chat at the top and opens it', () => {
    const asked: Chat = {id: 'a', title: 'Hello', asked: true};
    const {chats, open} = addChat([asked], () => 'b');
    expect(chats.map((chat) => chat.id)).toEqual(['b', 'a']);
    expect(open).toBe('b');
  });

  it('opens the empty chat that is already there, so pressing twice does not pile up empty ones', () => {
    const empty: Chat = {id: 'e', title: 'New chat', asked: false};
    const list = [{id: 'a', title: 'Hello', asked: true}, empty];
    const result = addChat(list, () => 'x');
    expect(result.chats).toBe(list);
    expect(result.open).toBe('e');
  });

  it('does not take a chat that was asked a question for an empty one, even if the question was "New chat"', () => {
    const list: Chat[] = [{id: 'a', title: 'New chat', asked: true}];
    expect(addChat(list, () => 'b').chats).toHaveLength(2);
  });
});

describe('a question asked in a chat', () => {
  it('names the chat after its first question', () => {
    const list = askedIn([{id: 'a', title: 'New chat', asked: false}], 'a', 'Show the sales');
    expect(list[0]).toEqual({id: 'a', title: 'Show the sales', asked: true});
  });

  it('does not rename it for a later question', () => {
    const once = askedIn([{id: 'a', title: 'New chat', asked: false}], 'a', 'First');
    expect(askedIn(once, 'a', 'Second')).toBe(once);
  });

  it('leaves the other chats alone', () => {
    const list: Chat[] = [
      {id: 'a', title: 'New chat', asked: false},
      {id: 'b', title: 'New chat', asked: false},
    ];
    const out = askedIn(list, 'b', 'Hi');
    expect(out[0]).toBe(list[0]);
    expect(out[1].title).toBe('Hi');
  });
});
